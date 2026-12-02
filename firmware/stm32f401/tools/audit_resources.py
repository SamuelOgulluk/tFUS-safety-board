"""Audit compiled STM32F401RE ELF/BIN images for Flash, RAM, stack, and IRQ vectors.

Structure of this file:
1. STM32F401RE memory map, ELF constants, and required Cortex-M4/STM32 vector list.
2. `ElfResourceAuditor` — parses ELF32 little-endian sections and symbol tables,
   verifies initial stack pointer, Reset_Handler entry, SRAM + 8 KB stack budget,
   and checks that every safety-critical exception and IRQ vector is connected.
3. CLI entry point writing `resource_audit.json` per variant and `resource_summary.json`.
"""

import hashlib
import json
import struct
from pathlib import Path

# =============================================================================
# 1. STM32F401RE memory map, ELF constants, and required vector table entries
# =============================================================================

FW_ROOT = Path(__file__).resolve().parents[1]
VARIANTS = ("production", "bench", "production_uart1")

# STM32F401RE SRAM: 96 KB from 0x2000_0000 to 0x2001_8000.
SRAM_BASE = 0x20000000
SRAM_SIZE_BYTES = 96 * 1024
SRAM_END = SRAM_BASE + SRAM_SIZE_BYTES
MIN_STACK_RESERVE_BYTES = 8 * 1024

# ELF32 little-endian header offsets and section flags/types.
ELF_MAGIC = b"\x7fELF"
ELF_CLASS_32 = 1
ELF_DATA_LSB = 1
ELF_OFF_ENTRY = 24
ELF_OFF_SHOFF = 32
ELF_OFF_SH_META = 46
SHF_ALLOC = 0x2
SHT_SYMTAB = 2

# Cortex-M4 vector table layout: 16 core system exceptions followed by STM32 IRQs.
CORTEX_M_IRQ_VECTOR_OFFSET = 16

REQUIRED_CORE_VECTORS = (
    (2, "NMI_Handler"),
    (3, "HardFault_Handler"),
    (4, "MemManage_Handler"),
    (5, "BusFault_Handler"),
    (6, "UsageFault_Handler"),
)

REQUIRED_IRQ_VECTORS = (
    (8, "EXTI2_IRQHandler"),
    (9, "EXTI3_IRQHandler"),
    (18, "ADC_IRQHandler"),
    (30, "TIM4_IRQHandler"),
    (37, "USART1_IRQHandler"),
    (38, "USART2_IRQHandler"),
    (50, "TIM5_IRQHandler"),
    (56, "DMA2_Stream0_IRQHandler"),
)


# =============================================================================
# 2. ElfResourceAuditor
# =============================================================================

class ElfResourceAuditor:
    """Verifies memory footprint and interrupt vector wiring of built firmware images."""

    def __init__(self, fw_root=FW_ROOT):
        """Bind the auditor to the STM32F401 firmware directory."""
        self.fw_root = Path(fw_root)

    @staticmethod
    def _read_c_string(table, offset):
        """Decode a NUL-terminated ASCII string from an ELF string table."""
        end = table.index(0, offset)
        return table[offset:end].decode("ascii")

    def _parse_elf(self, elf_bytes):
        """Return `(entry_addr, sections, symbols)` from an ELF32 little-endian binary."""
        if (
            elf_bytes[:4] != ELF_MAGIC
            or elf_bytes[4] != ELF_CLASS_32
            or elf_bytes[5] != ELF_DATA_LSB
        ):
            raise AssertionError("Not a valid 32-bit little-endian ELF image")

        entry = struct.unpack_from("<I", elf_bytes, ELF_OFF_ENTRY)[0]
        shoff = struct.unpack_from("<I", elf_bytes, ELF_OFF_SHOFF)[0]
        shentsize, shnum, shstrndx = struct.unpack_from("<HHH", elf_bytes, ELF_OFF_SH_META)

        raw_sections = [
            struct.unpack_from("<10I", elf_bytes, shoff + idx * shentsize)
            for idx in range(shnum)
        ]
        strtab_sec = raw_sections[shstrndx]
        sh_names = elf_bytes[strtab_sec[4]:strtab_sec[4] + strtab_sec[5]]

        sections = [
            {
                "name": self._read_c_string(sh_names, sec[0]),
                "type": sec[1],
                "flags": sec[2],
                "addr": sec[3],
                "offset": sec[4],
                "size": sec[5],
            }
            for sec in raw_sections
        ]

        symbols = {}
        for sec in raw_sections:
            if sec[1] != SHT_SYMTAB:
                continue
            strings_sec = raw_sections[sec[6]]
            sym_strings = elf_bytes[strings_sec[4]:strings_sec[4] + strings_sec[5]]
            for off in range(sec[4], sec[4] + sec[5], sec[9]):
                name_off, value, _size, _info, _other, _shndx = struct.unpack_from(
                    "<IIIBBH", elf_bytes, off
                )
                if name_off:
                    symbols[self._read_c_string(sym_strings, name_off)] = value

        return entry, sections, symbols

    @staticmethod
    def _verify_vectors(variant, binary, entry, symbols):
        """Assert that stack pointer, Reset_Handler, core faults, and required IRQs are wired."""
        initial_sp, reset_vec = struct.unpack("<II", binary[:8])
        assert initial_sp == SRAM_END, f"{variant}: unexpected initial SP {hex(initial_sp)}"
        assert reset_vec == entry and (entry & 1), f"{variant}: invalid Thumb reset entry"

        default_handler = symbols.get("Default_Handler")

        for vector_idx, handler in REQUIRED_CORE_VECTORS:
            vec = struct.unpack_from("<I", binary, vector_idx * 4)[0]
            assert vec == symbols[handler] and vec != default_handler, (variant, vector_idx, handler)

        for irq_num, handler in REQUIRED_IRQ_VECTORS:
            vec = struct.unpack_from("<I", binary, (CORTEX_M_IRQ_VECTOR_OFFSET + irq_num) * 4)[0]
            assert vec == symbols[handler] and vec != default_handler, (variant, irq_num, handler)

        return initial_sp

    def audit_variant(self, variant):
        """Audit one variant directory and write its `resource_audit.json`."""
        variant_dir = self.fw_root / "build" / variant
        elf_bytes = (variant_dir / "circuit_safety.elf").read_bytes()
        bin_bytes = (variant_dir / "circuit_safety.bin").read_bytes()

        entry, sections, symbols = self._parse_elf(elf_bytes)
        initial_sp = self._verify_vectors(variant, bin_bytes, entry, symbols)

        static_ram = sum(
            sec["size"]
            for sec in sections
            if (sec["flags"] & SHF_ALLOC) and (SRAM_BASE <= sec["addr"] < SRAM_END)
        )
        assert static_ram + MIN_STACK_RESERVE_BYTES <= SRAM_SIZE_BYTES, (
            f"{variant}: static RAM ({static_ram} B) leaves less than 8 KB for stack"
        )

        report = {
            "variant": variant,
            "flash_bytes": len(bin_bytes),
            "ram_static_bytes": static_ram,
            "ram_remaining_after_8kb_stack": SRAM_SIZE_BYTES - static_ram - MIN_STACK_RESERVE_BYTES,
            "entry": hex(entry),
            "initial_stack": hex(initial_sp),
            "all_required_vectors_connected": True,
            "sha256": hashlib.sha256(bin_bytes).hexdigest(),
            "sections": sections,
        }
        (variant_dir / "resource_audit.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        return {key: val for key, val in report.items() if key != "sections"}

    def audit_all(self, variants=VARIANTS):
        """Audit all firmware variants and write `build/resource_summary.json`."""
        summary = [self.audit_variant(variant) for variant in variants]
        summary_path = self.fw_root / "build" / "resource_summary.json"
        summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        return summary


# =============================================================================
# 3. CLI entry point
# =============================================================================

def main():
    """Run the resource audit across all firmware variants and print the JSON summary."""
    print(json.dumps(ElfResourceAuditor().audit_all(), indent=2))


if __name__ == "__main__":
    main()
