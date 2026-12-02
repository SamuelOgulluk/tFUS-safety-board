"""MATLAB bridge for neuronavigation (MBN): runs precalc_GUI via mbn_bridge.m and embeds its window.

Structure of this file:
1. `MbnBridge` — manages the background MATLAB process, status JSON polling,
   and Windows handle lookup for Qt embedding.
2. Module-level compatibility helpers (`find_matlab`, `find_window`).
"""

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
INSTALLS = [
    "C:/Program Files/MATLAB/R*/bin/matlab.exe",
    "/Applications/MATLAB_R*.app/bin/matlab",
    "/usr/local/MATLAB/R*/bin/matlab",
    "/opt/MATLAB/R*/bin/matlab",
]


# =============================================================================
# 1. MATLAB MBN bridge controller
# =============================================================================

class MbnBridge:
    """Runs MATLAB precalc_GUI in batch mode and mirrors its simulation summary to a JSON file."""

    def __init__(self):
        """Create a temporary workspace folder for status and stop-flag IPC files."""
        self.process = None
        self.folder = Path(tempfile.mkdtemp(prefix="tfus_mbn_"))
        self.status_file = self.folder / "status.json"
        self.stop_file = self.folder / "stop.flag"

    def running(self):
        """Return True while the spawned MATLAB subprocess is still alive."""
        return self.process is not None and self.process.poll() is None

    def start(self):
        """Launch MATLAB running `mbn_bridge.m` and return a user-facing status message."""
        if self.running():
            return "MATLAB is already running."
        if not (MATLAB_DIR.parent / "vendor" / "tFUS_neuronavigation").is_dir():
            return "vendor/tFUS_neuronavigation is missing: clone github.com/bastpg/tFUS_neuronavigation there."
        exe = self.find_matlab()
        if exe is None:
            return "MATLAB was not found: add it to the PATH."

        self.stop_file.unlink(missing_ok=True)
        self.status_file.unlink(missing_ok=True)
        command = (
            f"addpath({self._matlab_quote(MATLAB_DIR)}); "
            f"mbn_bridge({self._matlab_quote(self.status_file)}, {self._matlab_quote(self.stop_file)})"
        )
        flags = subprocess.CREATE_NO_WINDOW if WINDOWS else 0
        try:
            self.process = subprocess.Popen([exe, "-batch", command], creationflags=flags)
        except OSError as error:
            return f"MATLAB did not start ({error})."
        if not WINDOWS:
            return "Starting MATLAB. The MBN window opens on its own (embedding needs Windows)."
        return "Starting MATLAB. The MBN window appears here in about 30 s."

    def status(self):
        """Read the latest status dictionary written by `mbn_bridge.m`, or None if unavailable."""
        try:
            info = json.loads(self.status_file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        for key in ("targets", "labels", "missing"):
            info[key] = self._as_list(info.get(key))
        return info

    def stop(self, wait=8):
        """Signal `mbn_bridge.m` to exit cleanly, forcefully terminating the process tree on timeout."""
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

    # -------------------------------------------------------------------------
    # Auxiliary platform and serialization helpers
    # -------------------------------------------------------------------------

    @staticmethod
    def find_matlab():
        """Locate the MATLAB executable on PATH or in standard installation directories."""
        found = shutil.which("matlab")
        if found:
            return found
        for pattern in INSTALLS:
            installs = sorted(glob.glob(pattern), reverse=True)
            if installs:
                return installs[0]
        return None

    @staticmethod
    def find_window(title=TITLE):
        """Return the native HWND of the visible top-level window matching `title`, or 0."""
        if not WINDOWS:
            return 0
        from ctypes import wintypes

        user32 = ctypes.windll.user32
        found = []

        def visit(hwnd, _):
            """EnumWindows callback collecting the first visible window with an exact title match."""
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

    @staticmethod
    def _as_list(value):
        """Normalize MATLAB `jsonencode` output where 1-element arrays serialize as scalars."""
        if value is None:
            return []
        return value if isinstance(value, list) else [value]

    @staticmethod
    def _matlab_quote(path):
        """Format a filesystem path as a MATLAB single-quoted string literal."""
        return "'" + str(path).replace("'", "''") + "'"


# =============================================================================
# 2. Module-level compatibility helpers
# =============================================================================

find_matlab = MbnBridge.find_matlab
find_window = MbnBridge.find_window
