"""Reproducible ARM Cortex-M4F firmware builder for the STM32F401RE safety board.

Structure of this file:
1. Toolchain paths, target architecture flags, and source manifest.
2. `FirmwareBuilder` — generates `profile.c`, compiles all C/assembly units with
   the pinned Zig/Clang toolchain, links `circuit_safety.elf`, extracts the raw
   flash image `circuit_safety.bin`, and writes `build.json`.
3. Module-level compatibility helpers (`run`, `build`) and CLI entry point.

Compiler toolchain is pinned by `setup_firmware_toolchain.py` (Zig 0.14.1 / Clang 19.1.7).
"""

import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

# =============================================================================
# 1. Toolchain paths, compiler flags, and source manifest
# =============================================================================

FW_ROOT = Path(__file__).resolve().parent
REPO_ROOT = FW_ROOT.parents[1]
TOOLS_DIR = FW_ROOT / "tools"

if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from calibration_profile import generate  # noqa: E402

ZIG_BIN_NAME = "zig.exe" if os.name == "nt" else "zig"
ZIG = Path(os.environ.get("SAFETY_ZIG", str(REPO_ROOT / "firmware" / ".tools" / "zig" / ZIG_BIN_NAME)))
COMPILER_LABEL = "Zig 0.14.1 / clang 19.1.7"

# Keep Zig caches inside the repository so builds stay self-contained and reproducible.
os.environ["ZIG_GLOBAL_CACHE_DIR"] = str(REPO_ROOT / "firmware" / ".tools" / "cache")
os.environ["ZIG_LOCAL_CACHE_DIR"] = str(FW_ROOT / "build" / ".zig-cache")

# Target flags shared across compilation, assembly, and linking (Cortex-M4F hard-float).
TARGET_FLAGS = [
    "-target", "thumb-freestanding-eabihf",
    "-mcpu=cortex_m4+vfp4d16sp",
    "-mfloat-abi=hard",
    "-std=c11",
    "-O2",
]

# Strict freestanding C compilation flags (warnings are errors).
COMMON_C_FLAGS = [
    "-g",
    "-ffreestanding",
    "-fno-builtin",
    "-fno-math-errno",
    "-fno-unwind-tables",
    "-fno-asynchronous-unwind-tables",
    "-ffunction-sections",
    "-fdata-sections",
    "-fstack-usage",
    "-Wall",
    "-Wextra",
    "-Werror",
    "-Iinclude",
    "-Ivendor",
]

LINKER_SCRIPT = "stm32f401re.ld"
ENTRY_SYMBOL = "Reset_Handler"

C_SOURCES = [
    "safety_core.c",
    "integrity.c",
    "crc32.c",
    "flow_monitor.c",
    "wire.c",
    "devices.c",
    "app.c",
    "board.c",
    "main.c",
    "runtime.c",
]
STARTUP_ASM = FW_ROOT / "vendor" / "startup_stm32f401xe.s"
DEFAULT_PROFILE = FW_ROOT / "profiles" / "bench_example.json"


# =============================================================================
# 2. FirmwareBuilder
# =============================================================================

class FirmwareBuilder:
    """Compiles and links one STM32F401RE firmware variant (`production`, `bench`, UART1/2)."""

    def __init__(self, zig_path=ZIG, fw_root=FW_ROOT):
        """Bind the builder to the Zig compiler binary and firmware root directory."""
        self.zig_path = Path(zig_path)
        self.fw_root = Path(fw_root)

    def run_command(self, args):
        """Execute a compiler/linker invocation from the firmware directory."""
        print(f"BUILD {args[-1]}", flush=True)
        subprocess.run([str(arg) for arg in args], cwd=self.fw_root, env=os.environ, check=True)

    def _variant_dir(self, bench, uart):
        """Return the output build directory for a `(bench, uart)` variant."""
        prefix = "bench" if bench else "production"
        suffix = "_uart1" if uart == 1 else ""
        return self.fw_root / "build" / (prefix + suffix)

    def _compile_flags(self, bench, uart):
        """Assemble the full C compiler flag list for the requested variant."""
        return [
            *TARGET_FLAGS,
            *COMMON_C_FLAGS,
            f"-DFW_ALLOW_BENCH={int(bench)}",
            f"-DFW_HOST_UART={uart}",
        ]

    def build(self, bench=False, uart=2, profile=None):
        """Generate `profile.c`, compile all sources, link ELF/BIN, and write `build.json`."""
        out_dir = self._variant_dir(bench, uart)
        out_dir.mkdir(parents=True, exist_ok=True)

        profile_c = out_dir / "profile.c"
        meta = generate(profile or DEFAULT_PROFILE, profile_c)

        c_flags = self._compile_flags(bench, uart)
        asm_flags = [*TARGET_FLAGS, "-g"]
        sources = [*(self.fw_root / "src" / name for name in C_SOURCES), profile_c, STARTUP_ASM]

        objects = []
        for src in sources:
            obj = out_dir / f"{src.stem}.o"
            flags = asm_flags if src.suffix == ".s" else c_flags
            self.run_command([self.zig_path, "cc", *flags, "-c", src, "-o", obj])
            objects.append(obj)

        elf_path = out_dir / "circuit_safety.elf"
        bin_path = out_dir / "circuit_safety.bin"

        self.run_command([
            self.zig_path, "cc", *TARGET_FLAGS, "-nostdlib",
            *objects,
            f"-Wl,-T,{LINKER_SCRIPT}",
            "-Wl,--gc-sections",
            f"-Wl,-e,{ENTRY_SYMBOL}",
            "-o", elf_path,
        ])
        self.run_command([self.zig_path, "objcopy", "-O", "binary", elf_path, bin_path])

        binary_bytes = bin_path.read_bytes()
        meta.update({
            "bench": bench,
            "uart": uart,
            "compiler": COMPILER_LABEL,
            "binary_size": len(binary_bytes),
            "binary_sha256": hashlib.sha256(binary_bytes).hexdigest(),
        })
        (out_dir / "build.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
        print(json.dumps(meta, indent=2))
        return out_dir


# =============================================================================
# 3. Module-level compatibility helpers and CLI entry point
# =============================================================================

_DEFAULT_BUILDER = FirmwareBuilder()


def run(args):
    """Run one compiler/linker command inside the firmware directory."""
    _DEFAULT_BUILDER.run_command(args)


def build(bench=False, uart=2, profile=None):
    """Build one firmware variant and return its output directory."""
    return _DEFAULT_BUILDER.build(bench=bench, uart=uart, profile=profile)


def main():
    """CLI entry point supporting `--bench`, `--uart {1,2}`, and `--profile`."""
    parser = argparse.ArgumentParser(description="Build STM32F401RE safety firmware.")
    parser.add_argument("--bench", action="store_true", help="Allow synthetic bench calibration profile.")
    parser.add_argument("--uart", type=int, choices=[1, 2], default=2, help="Host UART peripheral (1 or 2).")
    parser.add_argument("--profile", help="Path to a calibration profile JSON file.")
    args = parser.parse_args()
    build(bench=args.bench, uart=args.uart, profile=args.profile)


if __name__ == "__main__":
    main()
