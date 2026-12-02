"""End-to-end integration tests: real C firmware parser/app <-> Python `SafetyClient`.

Structure of this file:
1. Build configuration for the native C protocol harness (`native_server.exe`).
2. `NativeSerial` — line-oriented pipe bridge speaking hex frames to `native_server.exe`.
3. `Integration` — 9 end-to-end protocol/state-machine tests.
4. CLI runner writing `build/tests/integration_results.json`.

Note: this harness tests the real compiled C `wire.c` + `app.c` + `safety_core.c`
logic; it does not emulate STM32 peripherals or analog hardware.
"""

import json
import queue
import subprocess
import sys
import threading
import time
import unittest
from pathlib import Path

# =============================================================================
# 1. Build configuration and compilation of `native_server.exe`
# =============================================================================

FW_ROOT = Path(__file__).resolve().parents[1]
TOOLS_DIR = FW_ROOT / "tools"
for path in (TOOLS_DIR, FW_ROOT):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import build  # noqa: E402
from safety_client import Decoder, SafetyClient, encode  # noqa: E402

OUT_DIR = FW_ROOT / "build" / "tests"
EXE_PATH = OUT_DIR / "native_server.exe"

SERVER_C_FLAGS = [
    "-std=c11",
    "-O2",
    "-Wall",
    "-Wextra",
    "-Werror",
    "-Wno-misleading-indentation",
    "-Iinclude",
]
SERVER_SOURCES = [
    "tests/native_server.c",
    "src/safety_core.c",
    "src/integrity.c",
    "src/crc32.c",
    "src/wire.c",
    "src/app.c",
]

# Fault bit positions mirrored from `include/safety_core.h`
FAULT_HOST_LOST = 1 << 4
FAULT_PROTOCOL = 1 << 5
FAULT_STOP = 1 << 17


def compile_native_server() -> Path:
    """Generate `profile.c` and compile `native_server.exe` with the pinned Zig compiler."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    profile_c = OUT_DIR / "profile.c"
    build.generate(FW_ROOT / "profiles" / "bench_example.json", profile_c)
    build.run([build.ZIG, "cc", *SERVER_C_FLAGS, *SERVER_SOURCES, profile_c, "-o", EXE_PATH])
    return EXE_PATH


compile_native_server()


# =============================================================================
# 2. Subprocess serial transport bridge (`NativeSerial`)
# =============================================================================

class NativeSerial:
    """Fake serial transport connected via stdin/stdout pipes to `native_server.exe`."""

    def __init__(self, exe_path=EXE_PATH):
        """Launch `native_server.exe` and prepare its thread-safe RX queue."""
        self.proc = subprocess.Popen(
            [str(exe_path)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
            bufsize=1,
        )
        self.lock = threading.Lock()
        self.rx = queue.Queue()
        self.closed = False

    def command(self, line: str):
        """Send one harness command line and collect emitted `F <hex>` frames until `END`."""
        with self.lock:
            self.proc.stdin.write(line + "\n")
            self.proc.stdin.flush()
            while True:
                reply = self.proc.stdout.readline().strip()
                if reply == "END":
                    return
                if reply.startswith("F "):
                    self.rx.put(bytes.fromhex(reply[2:]))
                elif not reply:
                    raise RuntimeError("Native server exited unexpectedly")

    def write(self, data: bytes) -> int:
        """Feed raw serial bytes into the C `wire_feed()` parser."""
        self.command("X " + data.hex())
        return len(data)

    def read(self, _size: int) -> bytes:
        """Pop the next frame emitted by the C server or return empty bytes on timeout."""
        try:
            return self.rx.get(timeout=0.02)
        except queue.Empty:
            return b""

    def step(self, milliseconds: int):
        """Advance simulated firmware time by `milliseconds` ms."""
        self.command(f"T {milliseconds}")

    def ack(self):
        """Assert the simulated physical `ARMED` key and advance 1 ms."""
        self.command("A")

    def close(self):
        """Terminate `native_server.exe` cleanly."""
        if not self.closed:
            self.closed = True
            self.proc.stdin.close()
            self.proc.wait(timeout=2)
            self.proc.stdout.close()


# =============================================================================
# 3. End-to-end integration test suite
# =============================================================================

class Integration(unittest.TestCase):
    """End-to-end tests exercising C `safety_core`/`app`/`wire` via Python `SafetyClient`."""

    def setUp(self):
        self.serial = NativeSerial()
        self.client = SafetyClient("FAKE", allow_bench=True, serial_instance=self.serial)

    def tearDown(self):
        self.client.close()

    @staticmethod
    def _sample_config() -> dict:
        return json.loads((FW_ROOT / "profiles" / "bench_shot_example.json").read_text(encoding="utf-8"))

    def _bring_to_ready(self) -> int:
        """Configure the board, settle 40 ms to `WAIT_ACK`, arm, and verify `READY`."""
        digest = self.client.configure(self._sample_config())
        self.serial.step(40)
        self.assertEqual(self.client.status()["state"], 3)
        self.serial.ack()
        self.assertEqual(self.client.status()["state"], 4)
        return digest

    def test_roundtrip_ranges_manual_ack_and_stop(self):
        self.assertEqual(self.client.status()["state"], 1)
        digest = self._bring_to_ready()
        self.client.start(digest)
        self.assertEqual(self.client.status()["state"], 5)
        self.client.stop()
        self.assertEqual(self.client.status()["state"], 1)

    def test_tr_report_reaches_python(self):
        self.serial.command("R 3 123456 20000 1 0")
        time.sleep(0.1)
        events = self.client.tr_events()
        self.assertEqual(len(events), 1)
        expected = [3, 123456, 20000, 1, 0]
        actual = [events[0][k] for k in ("index", "mcu_time_us", "interval_us", "rejected", "dropped")]
        self.assertEqual(actual, expected)
        self.assertEqual(self.client.tr_events(), [])

    def test_emergency_stop_latches_until_clear(self):
        digest = self._bring_to_ready()
        self.client.start(digest)
        self.client.emergency_stop()

        status = self.client.status()
        self.assertEqual(status["state"], 6)
        self.assertEqual(status["faults"], FAULT_STOP)
        self.assertFalse(status["configured"])

        with self.assertRaises(RuntimeError):
            self.client.configure(self._sample_config())

        self.client.clear_fault()
        self.assertEqual(self.client.status()["state"], 1)

    def test_host_timeout_stops(self):
        digest = self._bring_to_ready()
        self.client.start(digest)
        self.serial.step(251)

        status = self.client.status()
        self.assertEqual(status["state"], 6)
        self.assertTrue(status["faults"] & FAULT_HOST_LOST)

    def test_profile_requires_explicit_bench_opt_in(self):
        self.client.allow_bench = False
        with self.assertRaisesRegex(RuntimeError, "bench"):
            self.client.configure(self._sample_config())
        self.assertFalse(self.client.status()["configured"])

    def test_crc_error_removes_permit(self):
        digest = self._bring_to_ready()
        self.client.start(digest)

        corrupt = bytearray(encode(6, 100, self.client.session))
        corrupt[-1] ^= 1
        self.serial.write(corrupt)

        status = self.client.status()
        self.assertEqual(status["state"], 6)
        self.assertTrue(status["faults"] & FAULT_PROTOCOL)

    def test_wrong_digest_does_not_start(self):
        digest = self._bring_to_ready()
        with self.assertRaises(RuntimeError):
            self.client.start(digest ^ 1)
        self.assertEqual(self.client.status()["state"], 4)

    def test_shot_deadline_and_no_auto_restart(self):
        cfg = self._sample_config()
        cfg["duration_us"] = 50
        digest = self.client.configure(cfg)
        self.serial.step(40)
        self.serial.ack()
        self.client.start(digest)
        self.serial.step(1)

        status = self.client.status()
        self.assertEqual(status["state"], 1)
        self.assertFalse(status["configured"])

    def test_serial_decoder_resync(self):
        decoder = Decoder()
        frame = encode(1, 1, 1, b"abc")
        corrupt = bytearray(frame)
        corrupt[-1] ^= 1

        frames = decoder.feed(b"junk" + corrupt + frame)
        self.assertEqual(len(frames), 1)
        self.assertEqual(frames[0][3], b"abc")
        self.assertGreater(decoder.errors, 0)


# =============================================================================
# 4. CLI entry point
# =============================================================================

def main():
    """Run the C/Python integration suite and write `build/tests/integration_results.json`."""
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Integration)
    result = unittest.TextTestRunner(verbosity=2).run(suite)

    report = {
        "tests": result.testsRun,
        "failures": len(result.failures),
        "errors": len(result.errors),
    }
    (OUT_DIR / "integration_results.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    sys.exit(not result.wasSuccessful())


if __name__ == "__main__":
    main()
