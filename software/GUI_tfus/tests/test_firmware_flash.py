"""Unit tests for STM32F401RE firmware discovery, binary validation, and mass-storage flashing."""

import struct
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python"))
sys.dont_write_bytecode = True

import firmware_flash as ff


def test_firmware_discovery_and_profiles():
    manager = ff.FirmwareManager()
    assert manager.available()
    profiles = manager.list_profiles()
    names = {entry["path"].name for entry in profiles}
    assert "bench_example.json" in names
    # Shot configurations are not calibration profiles and must be filtered out.
    assert "bench_shot_example.json" not in names


def test_validate_real_binaries():
    manager = ff.FirmwareManager()
    for _key, _label, bench, uart in ff.VARIANTS:
        existing = manager.existing_binary(bench, uart)
        if existing is None:
            continue
        validated = manager.validate_binary(existing["path"])
        assert validated["initial_sp"] == ff.SRAM_TOP_ADDR
        assert validated["reset_handler"] & 1
        assert validated["size"] == existing["size"]


def test_validate_rejects_invalid_binaries():
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)

        tiny = root / "tiny.bin"
        tiny.write_bytes(b"\x00" * 16)
        try:
            ff.FirmwareManager.validate_binary(tiny)
            raise AssertionError("tiny binary accepted")
        except ValueError:
            pass

        bad_sp = root / "bad_sp.bin"
        bad_sp.write_bytes(struct.pack("<II", 0x20001000, 0x08000101) + b"\x00" * 512)
        try:
            ff.FirmwareManager.validate_binary(bad_sp)
            raise AssertionError("bad stack pointer accepted")
        except ValueError:
            pass

        bad_reset = root / "bad_reset.bin"
        bad_reset.write_bytes(struct.pack("<II", ff.SRAM_TOP_ADDR, 0x08000100) + b"\x00" * 512)
        try:
            ff.FirmwareManager.validate_binary(bad_reset)
            raise AssertionError("non-Thumb reset vector accepted")
        except ValueError:
            pass


def test_mass_storage_flash_success_and_fail_marker():
    original_settle = ff.MASS_STORAGE_SETTLE_S
    ff.MASS_STORAGE_SETTLE_S = 0.0
    try:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            src = root / "circuit_safety.bin"
            payload = struct.pack("<II", ff.SRAM_TOP_ADDR, 0x08000401) + (b"\xAA" * 512)
            src.write_bytes(payload)

            drive = root / "NODE_F401RE"
            drive.mkdir()
            target = {"kind": "mass_storage", "path": drive, "label": "Mock NUCLEO"}

            lines = []
            info = ff.FirmwareManager().flash_binary(src, target, on_line=lines.append)
            assert (drive / "circuit_safety.bin").read_bytes() == payload
            assert info["size"] == len(payload)
            assert any("Flash complete" in line for line in lines)

            # Simulate ST-LINK writing FAIL.TXT after a failed flash.
            (drive / "FAIL.TXT").write_text("SWD error", encoding="utf-8")
            try:
                ff.FirmwareManager().flash_binary(src, target)
                raise AssertionError("FAIL.TXT was ignored")
            except RuntimeError as err:
                assert "SWD error" in str(err)
    finally:
        ff.MASS_STORAGE_SETTLE_S = original_settle


if __name__ == "__main__":
    for test in (
        test_firmware_discovery_and_profiles,
        test_validate_real_binaries,
        test_validate_rejects_invalid_binaries,
        test_mass_storage_flash_success_and_fail_marker,
    ):
        test()
        print("ok", test.__name__)
