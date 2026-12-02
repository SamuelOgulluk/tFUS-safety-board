"""Run the full local firmware verification pipeline (builds, C/Python tests, audits).

Structure of this file:
1. Verification step definitions and Windows Application Control constants.
2. `CheckRunner` — executes each build/test/audit step sequentially, detects
   Windows Application Control blocking (error 4551) on native executables,
   and persists `build/check_results.json`.
3. CLI entry point.

Note: performs no Windows security modifications, flashing, or live serial I/O.
"""

import json
import subprocess
import sys
from pathlib import Path

# =============================================================================
# 1. Pipeline configuration and constants
# =============================================================================

FW_ROOT = Path(__file__).resolve().parent
REPO_ROOT = FW_ROOT.parents[1]

# Exit code emitted by `tools/test.py` when Windows blocks executing native `.exe` files.
EXIT_CODE_NATIVE_BLOCKED = 2
WINDOWS_APP_CONTROL_ERROR = 4551


# =============================================================================
# 2. CheckRunner
# =============================================================================

class CheckRunner:
    """Executes the ordered firmware verification steps and writes a JSON summary."""

    def __init__(self, fw_root=FW_ROOT, repo_root=REPO_ROOT):
        """Initialize the runner with firmware and repository root paths."""
        self.fw_root = Path(fw_root)
        self.repo_root = Path(repo_root)

    def _steps(self):
        """Return the ordered `(label, argv)` list of verification steps."""
        py = sys.executable
        return [
            ("build production", [py, str(self.fw_root / "build.py")]),
            ("build bench", [py, str(self.fw_root / "build.py"), "--bench"]),
            ("build UART1", [py, str(self.fw_root / "build.py"), "--uart", "1"]),
            ("C tests", [py, str(self.fw_root / "tools" / "test.py")]),
            ("Python adapter", [py, str(self.fw_root / "tools" / "test_client_python.py")]),
            ("C/Python integration", [py, str(self.fw_root / "tools" / "test_integration.py")]),
            ("resources", [py, str(self.fw_root / "tools" / "audit_resources.py")]),
            ("hardware interface", [py, str(self.fw_root / "tools" / "audit_hardware.py")]),
        ]

    def _is_native_blocked(self):
        """Inspect `native_latest_attempt.json` to detect Windows App Control error 4551."""
        attempt_path = self.fw_root / "build" / "tests" / "native_latest_attempt.json"
        if not attempt_path.exists():
            return False
        record = json.loads(attempt_path.read_text(encoding="utf-8"))
        return bool(record.get("blocked")) and record.get("windows_error") == WINDOWS_APP_CONTROL_ERROR

    def run_all(self):
        """Execute every verification step, save `build/check_results.json`, and return exit code."""
        results = []
        native_blocked = False

        for name, cmd in self._steps():
            print(f"\n{name}", flush=True)
            if name == "C/Python integration" and native_blocked:
                results.append({
                    "step": name,
                    "exit_code": EXIT_CODE_NATIVE_BLOCKED,
                    "blocked": True,
                    "reason": (
                        "Native C tests blocked by application control in this run; "
                        "integration server not launched"
                    ),
                })
                continue

            proc = subprocess.run(cmd, cwd=self.repo_root)
            row = {"step": name, "exit_code": proc.returncode}
            if name == "C tests" and proc.returncode == EXIT_CODE_NATIVE_BLOCKED:
                native_blocked = self._is_native_blocked()
                row["blocked"] = native_blocked
            results.append(row)

        summary_path = self.fw_root / "build" / "check_results.json"
        summary_path.parent.mkdir(parents=True, exist_ok=True)
        summary_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
        print(json.dumps(results, indent=2))
        return 1 if any(step["exit_code"] for step in results) else 0


# =============================================================================
# 3. CLI entry point
# =============================================================================

def main():
    """Run all local checks and exit non-zero if any step failed."""
    sys.exit(CheckRunner().run_all())


if __name__ == "__main__":
    main()
