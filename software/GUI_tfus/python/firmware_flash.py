"""Build and flash STM32F401RE safety firmware directly from the tFUS GUI.

Structure of this file:
1. STM32F401RE flash constants, variant descriptors, and tool search paths.
2. `FirmwareManager` — discovers calibration profiles, built binaries, and
   connected STM32 / NUCLEO-F401RE targets (ST-LINK USB Mass-Storage drive,
   STM32_Programmer_CLI, st-flash, openocd), validates vector tables, builds
   via `build.py`, and flashes with verification.
3. `FlashWorker` — background QThread executing build and/or flash steps
   without blocking the Qt UI thread.
4. `FirmwareFlashDialog` — themed one-click "Build & Flash" operator dialog
   integrated with `BoardPanel` (auto-disconnects serial before flash and
   reconnects after STM32 reset).
"""

import ctypes
import hashlib
import json
import os
import shutil
import struct
import subprocess
import sys
import time
from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QFileDialog, QGridLayout, QHBoxLayout,
    QMessageBox, QPlainTextEdit, QPushButton, QVBoxLayout,
)

# =============================================================================
# 1. STM32F401RE memory constants, build variants, and flash tool paths
# =============================================================================

AMBER_TEXT = "#d97706"
RED_TEXT = "#dc2626"

GUI_ROOT = Path(__file__).resolve().parent.parent
FIRMWARE_ROOT = GUI_ROOT.parent.parent / "firmware" / "stm32f401"
PROFILES_DIR = FIRMWARE_ROOT / "profiles"
CALIBRATION_CANDIDATE = GUI_ROOT / "safety" / "profile_candidate.json"
BUILD_SCRIPT = FIRMWARE_ROOT / "build.py"

# STM32F401RE flash/SRAM layout used to sanity-check every `.bin` before flashing.
FLASH_BASE_ADDR = 0x08000000
FLASH_SIZE_BYTES = 512 * 1024
SRAM_TOP_ADDR = 0x20018000
MIN_IMAGE_BYTES = 256

# Firmware build variants exposed in the GUI.
VARIANTS = (
    ("production", "Production — UART2 (USB ST-LINK, qualified profile only)", False, 2),
    ("bench", "Bench — UART2 (USB ST-LINK, allows synthetic bench profile)", True, 2),
    ("production_uart1", "Production — UART1 (PA9/PA10 header)", False, 1),
)

# Common installation paths for STMicroelectronics STM32CubeProgrammer CLI.
STM32_CLI_CANDIDATES = (
    Path("C:/Program Files/STMicroelectronics/STM32Cube/STM32CubeProgrammer/bin/STM32_Programmer_CLI.exe"),
    Path("C:/Program Files (x86)/STMicroelectronics/STM32Cube/STM32CubeProgrammer/bin/STM32_Programmer_CLI.exe"),
)

# Nucleo ST-LINK virtual USB mass-storage volume label prefixes.
NUCLEO_LABEL_PREFIXES = ("NODE_F401", "NOD_F401", "NODE_F4", "NOD_F4")
MASS_STORAGE_SETTLE_S = 2.5


# =============================================================================
# 2. Pure-Python firmware manager (discovery, validation, build, flash)
# =============================================================================

class FirmwareManager:
    """Discovers profiles/targets, validates `.bin` images, builds, and flashes the STM32F401RE."""

    def __init__(self, firmware_root=FIRMWARE_ROOT, candidate_profile=CALIBRATION_CANDIDATE):
        """Bind the manager to the STM32F401 firmware tree and optional GUI calibration candidate."""
        self.firmware_root = Path(firmware_root)
        self.candidate_profile = Path(candidate_profile)

    def available(self) -> bool:
        """Return True if the firmware directory and `build.py` are present on disk."""
        return (self.firmware_root / "build.py").is_file()

    def list_profiles(self) -> list[dict]:
        """List all valid firmware calibration profile JSON files (profiles/ + GUI candidate)."""
        candidates = []
        profiles_dir = self.firmware_root / "profiles"
        if profiles_dir.is_dir():
            candidates.extend(sorted(profiles_dir.glob("*.json")))
        if self.candidate_profile.is_file():
            candidates.append(self.candidate_profile)

        found = []
        for path in candidates:
            try:
                data = json.loads(path.read_text(encoding="utf-8-sig"))
            except (OSError, json.JSONDecodeError):
                continue
            # Filter out non-calibration files such as `bench_shot_example.json`.
            if not isinstance(data, dict) or "calibration_id" not in data or "rms_a_mv_sqrtw" not in data:
                continue
            qualified = data.get("qualified") is True
            freq_khz = data.get("frequency_hz", 0) / 1000.0
            tag = "QUALIFIED" if qualified else "BENCH / UNQUALIFIED"
            found.append({
                "path": path,
                "label": f"{path.name} — {freq_khz:g} kHz ({tag})",
                "calibration_id": data["calibration_id"],
                "qualified": qualified,
                "id": data.get("id", 0),
                "frequency_hz": data.get("frequency_hz", 0),
            })
        return found

    def variant_dir(self, bench: bool, uart: int) -> Path:
        """Return the build output directory for a `(bench, uart)` firmware variant."""
        prefix = "bench" if bench else "production"
        suffix = "_uart1" if uart == 1 else ""
        return self.firmware_root / "build" / (prefix + suffix)

    def existing_binary(self, bench: bool, uart: int) -> dict | None:
        """Return metadata for an already-built `circuit_safety.bin`, or None if absent."""
        out_dir = self.variant_dir(bench, uart)
        bin_path = out_dir / "circuit_safety.bin"
        if not bin_path.is_file():
            return None
        meta = {}
        meta_path = out_dir / "build.json"
        if meta_path.is_file():
            try:
                meta = json.loads(meta_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                meta = {}
        raw = bin_path.read_bytes()
        return {
            "path": bin_path,
            "size": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(),
            "meta": meta,
        }

    @staticmethod
    def validate_binary(bin_path: Path) -> dict:
        """Verify that `bin_path` has a valid STM32F401RE Cortex-M4 vector table."""
        path = Path(bin_path)
        if not path.is_file():
            raise ValueError(f"Firmware binary not found: {path}")

        data = path.read_bytes()
        size = len(data)
        if size < MIN_IMAGE_BYTES or size > FLASH_SIZE_BYTES:
            raise ValueError(
                f"Invalid STM32F401RE binary size ({size} bytes; expected {MIN_IMAGE_BYTES}..{FLASH_SIZE_BYTES})."
            )

        initial_sp, reset_vec = struct.unpack_from("<II", data, 0)
        if initial_sp != SRAM_TOP_ADDR:
            raise ValueError(
                f"Invalid initial stack pointer 0x{initial_sp:08x} "
                f"(expected STM32F401RE SRAM top 0x{SRAM_TOP_ADDR:08x})."
            )
        if not (FLASH_BASE_ADDR <= reset_vec < (FLASH_BASE_ADDR + FLASH_SIZE_BYTES)) or not (reset_vec & 1):
            raise ValueError(
                f"Invalid Thumb Reset_Handler vector 0x{reset_vec:08x} "
                f"(expected inside 0x{FLASH_BASE_ADDR:08x}..0x{FLASH_BASE_ADDR + FLASH_SIZE_BYTES:08x})."
            )

        return {
            "path": path,
            "size": size,
            "sha256": hashlib.sha256(data).hexdigest(),
            "initial_sp": initial_sp,
            "reset_handler": reset_vec,
        }

    @staticmethod
    def _windows_volume_label(root: str) -> str:
        """Read the filesystem volume label of a Windows drive root (e.g. `E:\\`)."""
        if os.name != "nt":
            return ""
        buf = ctypes.create_unicode_buffer(261)
        fs_buf = ctypes.create_unicode_buffer(261)
        try:
            ok = ctypes.windll.kernel32.GetVolumeInformationW(
                ctypes.c_wchar_p(root),
                buf, len(buf), None, None, None, fs_buf, len(fs_buf),
            )
            return buf.value.strip() if ok else ""
        except OSError:
            return ""

    @classmethod
    def _detect_nucleo_drives(cls) -> list[dict]:
        """Detect mounted NUCLEO-F401RE ST-LINK USB Mass-Storage drives (zero dependencies)."""
        drives = []
        if os.name == "nt":
            bitmask = ctypes.windll.kernel32.GetLogicalDrives()
            for idx in range(26):
                if not (bitmask & (1 << idx)):
                    continue
                letter = chr(ord("A") + idx)
                root = f"{letter}:\\"
                # Skip fixed local hard disks (DRIVE_FIXED = 3) unless label explicitly matches.
                drive_type = ctypes.windll.kernel32.GetDriveTypeW(ctypes.c_wchar_p(root))
                if drive_type not in (2, 3):  # 2 = removable, 3 = fixed
                    continue
                vol_label = cls._windows_volume_label(root)
                upper_label = vol_label.upper()
                root_path = Path(root)
                is_nucleo_label = any(upper_label.startswith(prefix) for prefix in NUCLEO_LABEL_PREFIXES)
                has_mbed_marker = drive_type == 2 and (root_path / "MBED.HTM").is_file()
                if is_nucleo_label or has_mbed_marker:
                    name = vol_label or "NUCLEO"
                    drives.append({
                        "kind": "mass_storage",
                        "id": str(root_path),
                        "path": root_path,
                        "label": f"NUCLEO Mass Storage — {name} ({root})",
                    })
        else:
            for base in (Path("/Volumes"), Path("/media"), Path("/run/media")):
                if not base.is_dir():
                    continue
                for mount in base.glob("*"):
                    candidates = [mount] if mount.is_dir() else []
                    if base.name != "Volumes":
                        candidates = list(mount.glob("*"))
                    for item in candidates:
                        if not item.is_dir():
                            continue
                        upper_name = item.name.upper()
                        if any(upper_name.startswith(p) for p in NUCLEO_LABEL_PREFIXES) or (item / "MBED.HTM").is_file():
                            drives.append({
                                "kind": "mass_storage",
                                "id": str(item),
                                "path": item,
                                "label": f"NUCLEO Mass Storage — {item}",
                            })
        return drives

    @staticmethod
    def _detect_cli_programmers() -> list[dict]:
        """Detect installed SWD flasher CLIs (`STM32_Programmer_CLI`, `st-flash`, `openocd`)."""
        found = []

        stm32_cli = shutil.which("STM32_Programmer_CLI")
        if not stm32_cli:
            for candidate in STM32_CLI_CANDIDATES:
                if candidate.is_file():
                    stm32_cli = str(candidate)
                    break
        if stm32_cli:
            found.append({
                "kind": "stm32_cli",
                "id": stm32_cli,
                "path": Path(stm32_cli),
                "label": "STM32CubeProgrammer CLI (SWD + verify)",
            })

        st_flash = shutil.which("st-flash")
        if st_flash:
            found.append({
                "kind": "st_flash",
                "id": st_flash,
                "path": Path(st_flash),
                "label": "st-flash (SWD)",
            })

        openocd = shutil.which("openocd")
        if openocd:
            found.append({
                "kind": "openocd",
                "id": openocd,
                "path": Path(openocd),
                "label": "OpenOCD (ST-LINK SWD + verify)",
            })

        return found

    def list_targets(self) -> list[dict]:
        """Return all auto-detected STM32/NUCLEO flashing targets in recommended order."""
        return self._detect_nucleo_drives() + self._detect_cli_programmers()

    def build_firmware(self, bench: bool, uart: int, profile_path: Path | None = None, on_line=None) -> dict:
        """Compile the requested firmware variant using `build.py` and return binary metadata."""
        script = self.firmware_root / "build.py"
        if not script.is_file():
            raise FileNotFoundError(f"Firmware build script not found: {script}")

        cmd = [sys.executable, "-B", str(script), "--uart", str(uart)]
        if bench:
            cmd.append("--bench")
        if profile_path is not None:
            cmd.extend(["--profile", str(profile_path)])

        if on_line:
            on_line(f"$ {' '.join(cmd)}")

        proc = subprocess.Popen(
            cmd,
            cwd=self.firmware_root,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )
        output_lines = []
        assert proc.stdout is not None
        for line in proc.stdout:
            text = line.rstrip()
            output_lines.append(text)
            if on_line:
                on_line(text)
        code = proc.wait()
        if code != 0:
            tail = "\n".join(output_lines[-10:])
            raise RuntimeError(f"Firmware build failed (exit code {code}):\n{tail}")

        info = self.existing_binary(bench, uart)
        if info is None:
            raise RuntimeError("Build succeeded but circuit_safety.bin was not produced.")
        return info

    def flash_binary(self, bin_path: Path, target: dict, on_line=None) -> dict:
        """Validate `bin_path` and program it to the selected STM32/NUCLEO `target`."""
        info = self.validate_binary(bin_path)
        kind = target["kind"]
        if on_line:
            on_line(
                f"Validated {info['path'].name}: {info['size']} bytes, "
                f"SP=0x{info['initial_sp']:08x}, Reset=0x{info['reset_handler']:08x}, "
                f"SHA-256={info['sha256'][:16]}..."
            )

        if kind == "mass_storage":
            self._flash_mass_storage(info["path"], Path(target["path"]), on_line)
        elif kind == "stm32_cli":
            cmd = [
                str(target["path"]),
                "-c", "port=SWD",
                "-w", str(info["path"]), f"0x{FLASH_BASE_ADDR:08X}",
                "-v", "-rst",
            ]
            self._run_flasher_cli(cmd, on_line)
        elif kind == "st_flash":
            cmd = [str(target["path"]), "--reset", "write", str(info["path"]), f"0x{FLASH_BASE_ADDR:08X}"]
            self._run_flasher_cli(cmd, on_line)
        elif kind == "openocd":
            posix_bin = info["path"].as_posix()
            cmd = [
                str(target["path"]),
                "-f", "interface/stlink.cfg",
                "-f", "target/stm32f4x.cfg",
                "-c", f"program {{{posix_bin}}} 0x{FLASH_BASE_ADDR:08X} verify reset exit",
            ]
            self._run_flasher_cli(cmd, on_line)
        else:
            raise ValueError(f"Unsupported flash target type: {kind}")

        return info

    @staticmethod
    def _flash_mass_storage(bin_path: Path, mount_dir: Path, on_line=None):
        """Copy `bin_path` to a mounted NUCLEO ST-LINK USB drive and verify no `FAIL.TXT` appears."""
        if not mount_dir.is_dir():
            raise FileNotFoundError(f"Target drive is not accessible: {mount_dir}")

        destination = mount_dir / bin_path.name
        if on_line:
            on_line(f"Copying {bin_path.name} -> {destination} ...")

        raw = bin_path.read_bytes()
        with destination.open("wb") as handle:
            handle.write(raw)
            handle.flush()
            try:
                os.fsync(handle.fileno())
            except OSError:
                pass

        if on_line:
            on_line("Waiting for ST-LINK mass-storage programming and MCU reset...")
        time.sleep(MASS_STORAGE_SETTLE_S)

        fail_marker = mount_dir / "FAIL.TXT"
        if fail_marker.is_file():
            reason = fail_marker.read_text(encoding="utf-8", errors="replace").strip()
            raise RuntimeError(f"ST-LINK reported flash failure (FAIL.TXT): {reason}")

        if on_line:
            on_line("Flash complete (ST-LINK mass-storage programming succeeded).")

    @staticmethod
    def _run_flasher_cli(cmd: list[str], on_line=None):
        """Run an external SWD flasher CLI and stream its output."""
        if on_line:
            on_line(f"$ {' '.join(cmd)}")
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )
        lines = []
        assert proc.stdout is not None
        for line in proc.stdout:
            text = line.rstrip()
            lines.append(text)
            if on_line:
                on_line(text)
        code = proc.wait()
        if code != 0:
            raise RuntimeError(f"Flash command failed (exit code {code}):\n" + "\n".join(lines[-10:]))


# =============================================================================
# 3. Background QThread worker
# =============================================================================

class FlashWorker(QThread):
    """Runs firmware compilation and/or flashing off the Qt UI thread."""

    progress = Signal(str)
    done = Signal(bool, str)

    def __init__(self, manager: FirmwareManager, *, do_build: bool, do_flash: bool,
                 bench: bool, uart: int, profile_path: Path | None,
                 bin_path: Path | None, target: dict | None):
        """Configure the requested build/flash operation."""
        super().__init__()
        self.manager = manager
        self.do_build = do_build
        self.do_flash = do_flash
        self.bench = bench
        self.uart = uart
        self.profile_path = profile_path
        self.bin_path = bin_path
        self.target = target

    def run(self):
        """Execute build and/or flash and emit completion status."""
        try:
            bin_path = self.bin_path
            if self.do_build:
                self.progress.emit("--- Building STM32F401RE firmware ---")
                built = self.manager.build_firmware(
                    bench=self.bench,
                    uart=self.uart,
                    profile_path=self.profile_path,
                    on_line=self.progress.emit,
                )
                bin_path = built["path"]
                self.progress.emit(
                    f"Build OK: {bin_path.name} ({built['size']} bytes, SHA-256 {built['sha256'][:16]}...)"
                )

            if self.do_flash:
                if bin_path is None:
                    raise ValueError("No firmware .bin file selected or built.")
                if self.target is None:
                    raise ValueError("No STM32 / NUCLEO target detected or selected.")
                self.progress.emit("--- Flashing STM32F401RE ---")
                info = self.manager.flash_binary(bin_path, self.target, on_line=self.progress.emit)
                self.done.emit(
                    True,
                    f"Flashed {info['path'].name} ({info['size']} B) to {self.target['label']}.",
                )
            else:
                self.done.emit(True, f"Firmware built successfully: {bin_path}")
        except Exception as exc:
            self.progress.emit(f"ERROR: {exc}")
            self.done.emit(False, str(exc))


# =============================================================================
# 4. Operator dialog (`FirmwareFlashDialog`)
# =============================================================================

class FirmwareFlashDialog(QDialog):
    """One-click Build & Flash dialog integrated with `BoardPanel`."""

    def __init__(self, board_panel, colors, log, parent=None):
        """Build the firmware build/flash dialog and populate profiles and connected targets."""
        super().__init__(parent or board_panel)
        self.board_panel = board_panel
        self.colors = colors
        self.log = log
        self.manager = FirmwareManager()
        self.worker = None
        self.custom_bin = None
        self.reconnect_port = None

        self.setWindowTitle("Build & Flash STM32F401RE Firmware")
        self.resize(680, 520)
        self._build_ui()
        self._populate_profiles()
        self._refresh_targets()
        self._refresh_binary_info()

    def _build_ui(self):
        """Assemble the configuration cards, action buttons, and live output log."""
        from widgets import card, font, label, repolish

        root = QVBoxLayout(self)
        root.setContentsMargins(14, 14, 14, 14)
        root.setSpacing(10)

        # Card 1: Variant & calibration profile
        build_card = card("blue")
        bl = QVBoxLayout(build_card)
        bl.setContentsMargins(14, 12, 14, 12)
        bl.setSpacing(8)
        bl.addWidget(label("1. Firmware variant & calibration profile", "section"))

        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(6)

        grid.addWidget(label("Variant", "muted"), 0, 0)
        self.variant_box = QComboBox()
        for key, text, bench, uart in VARIANTS:
            self.variant_box.addItem(text, (key, bench, uart))
        self.variant_box.currentIndexChanged.connect(self._refresh_binary_info)
        grid.addWidget(self.variant_box, 0, 1, 1, 2)

        grid.addWidget(label("Profile", "muted"), 1, 0)
        self.profile_box = QComboBox()
        grid.addWidget(self.profile_box, 1, 1)
        browse_prof = QPushButton("Browse...", clicked=self._browse_profile)
        browse_prof.setProperty("role", "ghost")
        browse_prof.setProperty("scale", "small")
        grid.addWidget(browse_prof, 1, 2)

        grid.addWidget(label("Binary (.bin)", "muted"), 2, 0)
        self.bin_info = label("-", "muted")
        self.bin_info.setFont(font(9, mono=True))
        self.bin_info.setWordWrap(True)
        grid.addWidget(self.bin_info, 2, 1)
        browse_bin = QPushButton("Choose .bin...", clicked=self._browse_bin)
        browse_bin.setProperty("role", "ghost")
        browse_bin.setProperty("scale", "small")
        grid.addWidget(browse_bin, 2, 2)

        grid.setColumnStretch(1, 1)
        bl.addLayout(grid)
        root.addWidget(build_card)

        # Card 2: Flash target
        target_card = card("teal")
        tl = QVBoxLayout(target_card)
        tl.setContentsMargins(14, 12, 14, 12)
        tl.setSpacing(8)
        tl.addWidget(label("2. STM32 / NUCLEO flash target", "section"))

        trow = QHBoxLayout()
        trow.setSpacing(6)
        self.target_box = QComboBox()
        trow.addWidget(self.target_box, 1)
        refresh_btn = QPushButton("Scan", clicked=self._refresh_targets)
        refresh_btn.setProperty("role", "ghost")
        refresh_btn.setProperty("scale", "small")
        trow.addWidget(refresh_btn)
        pick_drive = QPushButton("Pick drive...", clicked=self._pick_drive)
        pick_drive.setProperty("role", "ghost")
        pick_drive.setProperty("scale", "small")
        pick_drive.setToolTip("Select a mounted NUCLEO mass-storage folder/drive manually (e.g. D:\\).")
        trow.addWidget(pick_drive)
        tl.addLayout(trow)

        self.reconnect_box = QCheckBox("Disconnect serial before flashing and reconnect automatically afterward")
        self.reconnect_box.setChecked(True)
        tl.addWidget(self.reconnect_box)
        root.addWidget(target_card)

        # Action row
        actions = QHBoxLayout()
        actions.setSpacing(8)
        self.build_btn = QPushButton("Build only", clicked=lambda: self._start_job(True, False))
        self.build_btn.setProperty("role", "ghost")
        self.flash_btn = QPushButton("Flash existing .bin", clicked=lambda: self._start_job(False, True))
        self.flash_btn.setProperty("role", "ghost")
        self.both_btn = QPushButton("Build && Flash", clicked=lambda: self._start_job(True, True))
        self.both_btn.setProperty("role", "go")
        self.close_btn = QPushButton("Close", clicked=self.reject)
        self.close_btn.setProperty("role", "ghost")

        for btn in (self.build_btn, self.flash_btn, self.both_btn, self.close_btn):
            btn.setMinimumHeight(32)
            repolish(btn)
        actions.addWidget(self.build_btn)
        actions.addWidget(self.flash_btn)
        actions.addWidget(self.both_btn, 1)
        actions.addWidget(self.close_btn)
        root.addLayout(actions)

        # Status + scrollable console output
        self.status_label = label("Ready.", "muted")
        self.status_label.setWordWrap(True)
        root.addWidget(self.status_label)

        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        self.output.setFont(font(9, mono=True))
        self.output.setPlaceholderText("Build and flash output will appear here...")
        root.addWidget(self.output, 1)

    def _populate_profiles(self):
        """Fill the profile dropdown with all discovered calibration JSON files."""
        self.profile_box.clear()
        for entry in self.manager.list_profiles():
            self.profile_box.addItem(entry["label"], entry["path"])
        if self.profile_box.count() == 0:
            self.profile_box.addItem("(No calibration profile found)", None)

    def _refresh_targets(self):
        """Scan for mounted NUCLEO mass-storage drives and installed ST-LINK CLI tools."""
        self.target_box.clear()
        for target in self.manager.list_targets():
            self.target_box.addItem(target["label"], target)
        if self.target_box.count() == 0:
            self.target_box.addItem("No NUCLEO drive or ST-LINK CLI detected — plug USB or click Pick drive...", None)

    def _refresh_binary_info(self):
        """Show size and SHA-256 of the selected custom or pre-built `.bin` image."""
        if self.custom_bin is not None:
            try:
                info = self.manager.validate_binary(self.custom_bin)
                self.bin_info.setText(
                    f"Custom: {info['path'].name} ({info['size']} B, SHA {info['sha256'][:12]}...)"
                )
                self.bin_info.setStyleSheet("")
            except ValueError as err:
                self.bin_info.setText(f"Invalid .bin: {err}")
                self.bin_info.setStyleSheet(f"color: {RED_TEXT}; font-weight: bold")
            return

        _key, bench, uart = self.variant_box.currentData()
        existing = self.manager.existing_binary(bench, uart)
        if existing is None:
            self.bin_info.setText("Not built yet — click Build only or Build & Flash.")
            self.bin_info.setStyleSheet(f"color: {AMBER_TEXT};")
            return
        cal_id = existing["meta"].get("calibration_id", "unknown")
        self.bin_info.setText(
            f"{existing['path'].parent.name}/circuit_safety.bin — "
            f"{existing['size']} B — SHA {existing['sha256'][:12]}... ({cal_id})"
        )
        self.bin_info.setStyleSheet("")

    def _browse_profile(self):
        """Select a custom calibration profile JSON file."""
        start_dir = str(self.manager.firmware_root / "profiles")
        picked, _ = QFileDialog.getOpenFileName(
            self, "Select calibration profile JSON", start_dir, "JSON profiles (*.json)"
        )
        if not picked:
            return
        path = Path(picked)
        self.profile_box.addItem(f"Custom: {path.name}", path)
        self.profile_box.setCurrentIndex(self.profile_box.count() - 1)

    def _browse_bin(self):
        """Select an existing `.bin` image to flash directly without rebuilding."""
        start_dir = str(self.manager.firmware_root / "build")
        picked, _ = QFileDialog.getOpenFileName(
            self, "Select STM32F401RE firmware binary", start_dir, "Firmware binaries (*.bin)"
        )
        if not picked:
            return
        self.custom_bin = Path(picked)
        self._refresh_binary_info()

    def _pick_drive(self):
        """Manually choose a mounted NUCLEO ST-LINK USB mass-storage drive/folder."""
        folder = QFileDialog.getExistingDirectory(self, "Select NUCLEO USB mass-storage drive (e.g. NODE_F401RE)")
        if not folder:
            return
        path = Path(folder)
        target = {
            "kind": "mass_storage",
            "id": str(path),
            "path": path,
            "label": f"Manual NUCLEO drive — {path}",
        }
        self.target_box.addItem(target["label"], target)
        self.target_box.setCurrentIndex(self.target_box.count() - 1)

    def _set_busy(self, busy: bool):
        """Disable interactive controls while compiling or flashing."""
        for widget in (self.variant_box, self.profile_box, self.target_box,
                       self.build_btn, self.flash_btn, self.both_btn, self.close_btn):
            widget.setEnabled(not busy)

    def _start_job(self, do_build: bool, do_flash: bool):
        """Validate safety preconditions, disconnect serial if flashing, and launch `FlashWorker`."""
        if self.worker is not None and self.worker.isRunning():
            return

        _key, bench, uart = self.variant_box.currentData()
        profile_path = self.profile_box.currentData()
        target = self.target_box.currentData()

        if do_flash:
            # Never flash while a shot is active.
            last = self.board_panel.last
            if last is not None and last.get("state") == 5:
                QMessageBox.critical(
                    self, "Refused", "Cannot flash firmware while the safety board is in FIRING state."
                )
                return
            if target is None:
                QMessageBox.warning(
                    self,
                    "No target selected",
                    "No NUCLEO drive or ST-LINK programmer was detected.\n\n"
                    "Plug the NUCLEO-F401RE USB cable and click Scan, or click Pick drive...",
                )
                return

        bin_path = None
        if not do_build:
            if self.custom_bin is not None:
                bin_path = self.custom_bin
            else:
                existing = self.manager.existing_binary(bench, uart)
                if existing is None:
                    QMessageBox.warning(
                        self, "Binary missing", "This variant is not built yet. Click 'Build & Flash'."
                    )
                    return
                bin_path = existing["path"]

        if do_flash:
            variant_text = self.variant_box.currentText()
            answer = QMessageBox.question(
                self,
                "Confirm firmware flash",
                f"Flash STM32F401RE firmware now?\n\n"
                f"Variant: {variant_text}\n"
                f"Target:  {target['label']}\n\n"
                "The safety board will reset and re-enter BOOT (10 s quiet history).",
            )
            if answer != QMessageBox.Yes:
                return

        # Auto-disconnect active serial link cleanly (opens PA_POWER first).
        self.reconnect_port = None
        if do_flash and self.reconnect_box.isChecked() and self.board_panel.link is not None:
            current_port = self.board_panel.link.port
            if current_port != "Simulator":
                self.reconnect_port = current_port
                self.board_panel.close_link("Disconnected for firmware flashing.")

        self.output.clear()
        self._set_busy(True)
        self.status_label.setText("Working..." if do_build and not do_flash else "Flashing STM32F401RE...")
        self.status_label.setStyleSheet("")

        self.worker = FlashWorker(
            self.manager,
            do_build=do_build,
            do_flash=do_flash,
            bench=bench,
            uart=uart,
            profile_path=profile_path,
            bin_path=bin_path,
            target=target,
        )
        self.worker.progress.connect(self.output.appendPlainText)
        self.worker.done.connect(self._on_job_done)
        self.worker.start()

    def _on_job_done(self, ok: bool, message: str):
        """Restore controls, log outcome, refresh binary info, and reconnect serial if requested."""
        self._set_busy(False)
        self.custom_bin = None
        self._refresh_binary_info()

        if ok:
            self.status_label.setText(message)
            ok_color = self.colors["ok"] if self.colors else "#15803d"
            self.status_label.setStyleSheet(f"color: {ok_color}; font-weight: bold")
            self.log(f"Firmware: {message}")
        else:
            self.status_label.setText(f"Failed: {message}")
            self.status_label.setStyleSheet(f"color: {RED_TEXT}; font-weight: bold")
            self.log(f"Firmware error: {message}")

        if ok and self.reconnect_port:
            port_to_open = self.reconnect_port
            self.reconnect_port = None
            self.board_panel.scan()
            idx = self.board_panel.port.findData(port_to_open)
            if idx >= 0:
                self.board_panel.port.setCurrentIndex(idx)
                self.board_panel.open_link(port_to_open)
                self.log(f"Firmware: reconnected to {port_to_open}.")
