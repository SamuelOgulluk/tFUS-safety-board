"""MBN stays in MATLAB: precalc_GUI runs through mbn_bridge.m and its window is embedded in Qt (Windows only)."""

import ctypes
import glob
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

MATLAB_DIR = Path(__file__).resolve().parent.parent / "matlab"
TITLE = "tFUS MBN bridge"
WINDOWS = sys.platform == "win32"
INSTALLS = ["C:/Program Files/MATLAB/R*/bin/matlab.exe", "/Applications/MATLAB_R*.app/bin/matlab",
            "/usr/local/MATLAB/R*/bin/matlab", "/opt/MATLAB/R*/bin/matlab"]


def find_matlab():
    found = shutil.which("matlab")
    if found:
        return found
    for pattern in INSTALLS:
        installs = sorted(glob.glob(pattern), reverse=True)
        if installs:
            return installs[0]
    return None


def find_window(title=TITLE):
    """Handle of the visible top-level window with this exact title, or 0 (always 0 outside Windows)."""
    if not WINDOWS:
        return 0
    from ctypes import wintypes
    user32 = ctypes.windll.user32
    found = []

    def visit(hwnd, _):
        length = user32.GetWindowTextLengthW(hwnd)
        if length and user32.IsWindowVisible(hwnd):
            buffer = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, buffer, length + 1)
            if buffer.value == title:
                found.append(hwnd)
                return False
        return True

    callback = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)(visit)
    user32.EnumWindows(callback, 0)
    return found[0] if found else 0


def as_list(value):
    """jsonencode writes a one-element array as a scalar."""
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def matlab_text(path):
    """Path as a MATLAB single-quoted string, with its quotes doubled."""
    return "'" + str(path).replace("'", "''") + "'"


class MbnBridge:
    """MATLAB process running precalc_GUI, with its results mirrored to a JSON file."""

    def __init__(self):
        self.process = None
        self.folder = Path(tempfile.mkdtemp(prefix="tfus_mbn_"))
        self.status_file = self.folder / "status.json"
        self.stop_file = self.folder / "stop.flag"

    def running(self):
        return self.process is not None and self.process.poll() is None

    def start(self):
        if self.running():
            return "MATLAB is already running."
        if not (MATLAB_DIR.parent / "vendor" / "tFUS_neuronavigation").is_dir():
            return "vendor/tFUS_neuronavigation is missing: clone github.com/bastpg/tFUS_neuronavigation there."
        exe = find_matlab()
        if exe is None:
            return "MATLAB was not found: add it to the PATH."
        self.stop_file.unlink(missing_ok=True)
        self.status_file.unlink(missing_ok=True)
        command = (f"addpath({matlab_text(MATLAB_DIR)}); "
                   f"mbn_bridge({matlab_text(self.status_file)}, {matlab_text(self.stop_file)})")
        flags = subprocess.CREATE_NO_WINDOW if WINDOWS else 0
        try:
            self.process = subprocess.Popen([exe, "-batch", command], creationflags=flags)
        except OSError as error:
            return f"MATLAB did not start ({error})."
        if not WINDOWS:
            return "Starting MATLAB. The MBN window opens on its own (embedding needs Windows)."
        return "Starting MATLAB. The MBN window appears here in about 30 s."

    def status(self):
        try:
            info = json.loads(self.status_file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        for key in ("targets", "labels", "missing"):
            info[key] = as_list(info.get(key))
        return info

    def stop(self, wait=8):
        if not self.running():
            return
        self.stop_file.touch()
        try:
            self.process.wait(wait)
        except subprocess.TimeoutExpired:
            if WINDOWS:
                subprocess.run(["taskkill", "/PID", str(self.process.pid), "/T", "/F"], capture_output=True)
            else:
                self.process.kill()
