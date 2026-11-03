"""MBN stays in MATLAB: precalc_GUI runs through mbn_bridge.m and its window is embedded in Qt."""

import ctypes
import json
import shutil
import subprocess
import tempfile
from ctypes import wintypes
from pathlib import Path

INTERFACE = Path(__file__).resolve().parent.parent / "interface"
TITLE = "tFUS MBN bridge"


def find_matlab():
    found = shutil.which("matlab")
    if found:
        return found
    installs = sorted(Path(r"C:\Program Files\MATLAB").glob("R*/bin/matlab.exe"), reverse=True)
    return str(installs[0]) if installs else None


def find_window(title=TITLE):
    """Handle of the visible top-level window with this exact title, or 0."""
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
        exe = find_matlab()
        if exe is None:
            return "MATLAB was not found."
        self.stop_file.unlink(missing_ok=True)
        self.status_file.unlink(missing_ok=True)
        command = f"addpath('{INTERFACE}'); mbn_bridge('{self.status_file}', '{self.stop_file}')"
        self.process = subprocess.Popen([exe, "-batch", command], creationflags=subprocess.CREATE_NO_WINDOW)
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
            subprocess.run(["taskkill", "/PID", str(self.process.pid), "/T", "/F"], capture_output=True)
