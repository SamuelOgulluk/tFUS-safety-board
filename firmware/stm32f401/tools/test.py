"""Compile and execute the native C firmware unit test suite (`test_firmware.exe`).

Structure of this file:
1. Compiler flags and C unit-test source manifest.
2. `NativeTestRunner` — generates `profile.c`, builds `test_firmware.exe` with the
   pinned Zig/Clang toolchain, executes it, and writes `test_results.json` (or
   `native_latest_attempt.json` if blocked by Windows Application Control).
3. CLI entry point.
"""

import json
import subprocess
import sys
import time
from pathlib import Path

# =============================================================================
# 1. Paths, flags, and native test source manifest
# =============================================================================

FW_ROOT = Path(__file__).resolve().parents[1]
if str(FW_ROOT) not in sys.path:
    sys.path.insert(0, str(FW_ROOT))

import build  # noqa: E402

NATIVE_C_FLAGS = [
    "-std=c11",
    "-O2",
    "-g",
    "-Wall",
    "-Wextra",
    "-Werror",
    "-Wno-misleading-indentation",
    "-Iinclude",
]

TEST_SOURCES = [
    "tests/test_firmware.c",
    "tests/test_monitors.c",
    "src/safety_core.c",
    "src/integrity.c",
    "src/crc32.c",
    "src/flow_monitor.c",
    "src/wire.c",
    "src/devices.c",
    "src/app.c",
]

TEST_TIMEOUT_S = 60
EXIT_CODE_BLOCKED = 2


# =============================================================================
# 2. NativeTestRunner
# =============================================================================

class NativeTestRunner:
    """Builds and executes the host-native C firmware verification binary."""

    def __init__(self, fw_root=FW_ROOT):
        """Configure paths for the test build directory and bench profile."""
        self.fw_root = Path(fw_root)
        self.out_dir = self.fw_root / "build" / "tests"

    def run(self) -> int:
        """Compile `test_firmware.exe`, run it, save JSON results, and return exit code."""
        self.out_dir.mkdir(parents=True, exist_ok=True)
        profile_c = self.out_dir / "profile.c"
        meta = build.generate(self.fw_root / "profiles" / "bench_example.json", profile_c)

        exe_path = self.out_dir / "test_firmware.exe"
        build.run([build.ZIG, "cc", *NATIVE_C_FLAGS, *TEST_SOURCES, profile_c, "-o", exe_path])

        started = time.time()
        try:
            proc = subprocess.run(
                [str(exe_path)],
                cwd=self.fw_root,
                capture_output=True,
                text=True,
                timeout=TEST_TIMEOUT_S,
            )
        except OSError as exc:
            attempt = {
                "blocked": True,
                "windows_error": getattr(exc, "winerror", None),
                "reason": str(exc),
            }
            (self.out_dir / "native_latest_attempt.json").write_text(
                json.dumps(attempt, indent=2), encoding="utf-8"
            )
            print("Native test launch blocked by Windows:", exc)
            return EXIT_CODE_BLOCKED

        print(proc.stdout, proc.stderr)
        report = {
            "exit_code": proc.returncode,
            "stdout": proc.stdout,
            "stderr": proc.stderr,
            "seconds": time.time() - started,
            "profile": meta,
        }
        (self.out_dir / "test_results.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        return proc.returncode


# =============================================================================
# 3. CLI entry point
# =============================================================================

def main():
    """Compile and execute the native C unit tests."""
    sys.exit(NativeTestRunner().run())


if __name__ == "__main__":
    main()
