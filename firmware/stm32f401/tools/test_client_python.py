"""Unit tests for the Python protocol v1 adapter (`tools/safety_client.py`).

Structure of this file:
1. `SerialModel` — in-memory protocol v1 board stub with deterministic reply queues.
2. `ClientTests` — 12 unit tests covering heartbeats, unit conversions, binary
   layout, bench opt-in, reader failure propagation, and decoder fuzz/resync.
3. CLI test runner writing `build/tests/python_results.json`.
"""

import json
import queue
import struct
import sys
import time
import unittest
import zlib
from pathlib import Path

FW_ROOT = Path(__file__).resolve().parents[1]
TOOLS_DIR = FW_ROOT / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from safety_client import (  # noqa: E402
    ACK,
    CLEAR,
    CONFIG,
    CONFIG_FIELDS,
    CONFIG_FORMAT,
    Decoder,
    ERROR,
    HEARTBEAT,
    INPUT_PA_READY,
    INPUT_PA_REQUESTED,
    MSG_STATUS,
    SESSION,
    START,
    STATUS,
    STOP,
    SYNC,
    SafetyClient,
    VERSION,
    config_from_gui,
    decode_status,
    encode,
)

BENCH_PROFILE_ID = 1396789809


# =============================================================================
# 1. In-memory serial board model
# =============================================================================

class SerialModel:
    """Minimal protocol v1 board simulator used to test `SafetyClient` without hardware."""

    def __init__(self):
        """Initialize the simulated board in state `SAFE` (1) with a bench profile."""
        self.queue = queue.Queue()
        self.closed = False
        self.sid = 0
        self.seq = 0
        self.state = 1
        self.digest = 0
        self.commands = []
        self.fail_read = False
        self.rx_config = None
        self.usable = 1

    def reply(self, kind: int, payload: bytes):
        """Enqueue one encoded frame for the client receive thread."""
        self.seq += 1
        self.queue.put(encode(kind, self.seq, self.sid, payload))

    def send_status(self):
        """Emit a 96-byte `MSG_STATUS` reflecting the current simulated state."""
        configured = int(self.state in (2, 3, 4, 5))
        payload = struct.pack(
            "<10I6f8H4I",
            VERSION, self.state, 0, BENCH_PROFILE_ID, 2, self.usable,
            1234, 0, 0, self.digest,
            0.0, 0.0, 0.0, 0.0, 2.0, 2.0,
            *([0] * 8),
            0, 0, 10000, configured,
        )
        self.reply(MSG_STATUS, payload)

    def write(self, frame: bytes) -> int:
        """Validate CRC/header of a frame written by `SafetyClient` and enqueue a reply."""
        assert frame[:2] == SYNC
        assert zlib.crc32(frame[2:-4]) == struct.unpack("<I", frame[-4:])[0]

        version, cmd, length, _seq, sid = struct.unpack_from("<BBHII", frame, 2)
        assert version == VERSION and len(frame) == 18 + length

        payload = frame[14:-4]
        self.commands.append((cmd, payload))
        result = 0

        if cmd == STATUS:
            self.send_status()
            return len(frame)
        if cmd == SESSION:
            self.sid = sid
        elif cmd == CONFIG:
            self.rx_config = struct.unpack(CONFIG_FORMAT, payload)
            self.digest = zlib.crc32(payload)
            self.state = 2
        elif cmd == START:
            if self.state == 4 and struct.unpack("<I", payload)[0] == self.digest:
                self.state = 5
            else:
                result = 1
        elif cmd in (STOP, CLEAR):
            self.state = 1

        reply_kind = ERROR if result else ACK
        self.reply(reply_kind, struct.pack("<5I", cmd, result, self.digest, self.state, 0))
        return len(frame)

    def read(self, _size: int) -> bytes:
        """Return the next queued frame or empty bytes on short poll timeout."""
        if self.fail_read:
            raise IOError("Injected disconnect")
        try:
            return self.queue.get(timeout=0.01)
        except queue.Empty:
            return b""

    def close(self):
        """Mark the simulated serial link closed."""
        self.closed = True


# =============================================================================
# 2. Adapter unit tests
# =============================================================================

class ClientTests(unittest.TestCase):
    """Unit test suite for `SafetyClient`, `Decoder`, `decode_status`, and `config_from_gui`."""

    def setUp(self):
        self.model = SerialModel()
        self.client = SafetyClient("FAKE", allow_bench=True, serial_instance=self.model)

    def tearDown(self):
        self.client.close()

    @staticmethod
    def _sample_config() -> dict:
        return json.loads((FW_ROOT / "profiles" / "bench_shot_example.json").read_text(encoding="utf-8"))

    def test_no_autonomous_heartbeat(self):
        count = len(self.model.commands)
        time.sleep(0.08)
        self.assertEqual(len(self.model.commands), count)

        self.client.renew()
        self.assertEqual(self.model.commands[-1][0], HEARTBEAT)

        count = len(self.model.commands)
        time.sleep(0.08)
        self.assertEqual(len(self.model.commands), count)

    def test_invalid_calibration_does_not_display_zero_power(self):
        self.model.usable = 0
        status = self.client.status()
        self.assertFalse(status["measurement_valid"])
        self.assertEqual(status["rms_upper_w"], (None, None))

    def test_monitor_channel_order(self):
        payload = bytearray(96)
        struct.pack_into("<8H", payload, 64, 101, 202, 303, 404, 505, 606, 707, 808)
        status = decode_status(payload)
        expected = {
            "rms_j1": 101,
            "rms_j2": 202,
            "threshold_j1_hi": 303,
            "threshold_j1_lo": 404,
            "threshold_j2_hi": 505,
            "threshold_j2_lo": 606,
            "rail_5v_div2": 707,
            "rail_3v3_div2": 808,
        }
        self.assertEqual(status["adc_monitor_counts"], expected)
        self.assertEqual(status["adc_monitor"], tuple(expected.values()))

    def test_pa_power_status_bits(self):
        payload = bytearray(96)
        struct.pack_into("<I", payload, 28, INPUT_PA_REQUESTED)
        status = decode_status(payload)
        self.assertTrue(status["pa_power_requested"])
        self.assertFalse(status["pa_power_ready"])

        struct.pack_into("<I", payload, 28, INPUT_PA_REQUESTED | INPUT_PA_READY)
        status = decode_status(payload)
        self.assertTrue(status["pa_power_requested"])
        self.assertTrue(status["pa_power_ready"])

    def test_actual_gui_units(self):
        limits = {
            "limits": {
                "mi": {"max": 1.9},
                "isppa": {"max": 190, "unit": "W/cm2"},
                "ispta": {"max": 720, "unit": "mW/cm2"},
            }
        }
        cfg = config_from_gui(
            {"f0_mhz": 0.517, "duration_s": 1},
            limits,
            profile_id=BENCH_PROFILE_ID,
            forward_peak_w=2,
            reflected_peak_w=2,
            short_average_w=2,
            long_average_w=0.1,
        )
        self.assertEqual(cfg["frequency_hz"], 517000)
        self.assertAlmostEqual(cfg["ispta_max"], 0.72)
        self.assertEqual(cfg["isppa_max"], 190)

    def test_configuration_exact_layout(self):
        cfg = self._sample_config()
        digest = self.client.configure(cfg)
        self.assertEqual(digest, self.model.digest)
        packed = struct.pack(CONFIG_FORMAT, *(cfg[key] for key in CONFIG_FIELDS))
        self.assertEqual(len(packed), 48)
        self.assertEqual(self.model.rx_config[:4], tuple(cfg[key] for key in CONFIG_FIELDS[:4]))
        self.assertEqual(self.model.state, 2)

    def test_requires_physical_ready(self):
        digest = self.client.configure(self._sample_config())
        with self.assertRaises(RuntimeError):
            self.client.start(digest)
        self.model.state = 4
        self.client.start(digest)
        self.assertEqual(self.model.state, 5)
        self.client.stop()
        self.assertEqual(self.model.state, 1)

    def test_bench_opt_in(self):
        self.client.allow_bench = False
        with self.assertRaisesRegex(RuntimeError, "bench"):
            self.client.configure(self._sample_config())
        self.assertFalse(any(cmd == CONFIG for cmd, _payload in self.model.commands))

    def test_profile_identity(self):
        cfg = self._sample_config()
        cfg["profile_id"] = 1
        with self.assertRaises(ValueError):
            self.client.configure(cfg)

    def test_reader_failure_stops_renewal(self):
        self.model.fail_read = True
        time.sleep(0.04)
        with self.assertRaises(IOError):
            self.client.renew()

    def test_close_sends_stop(self):
        self.client.close()
        self.assertEqual(self.model.commands[-1][0], STOP)
        self.assertTrue(self.model.closed)

    def test_decoder_noise_crc_and_fragmentation(self):
        decoder = Decoder()
        frame = encode(1, 42, 123, b"123456789")
        corrupt = bytearray(frame)
        corrupt[-1] ^= 1

        self.assertEqual(decoder.feed(b"noise" + corrupt + frame[:7]), [])
        decoded = decoder.feed(frame[7:])
        self.assertEqual(decoded, [(1, 42, 123, b"123456789")])
        self.assertGreater(decoder.errors, 0)
        self.assertEqual(zlib.crc32(b"123456789"), 0xCBF43926)


# =============================================================================
# 3. CLI entry point
# =============================================================================

def main():
    """Run all Python adapter unit tests and write `build/tests/python_results.json`."""
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(ClientTests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)

    out_path = FW_ROOT / "build" / "tests" / "python_results.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    report = {
        "tests": result.testsRun,
        "failures": len(result.failures),
        "errors": len(result.errors),
        "scope": "Python adapter with independent serial model; does not execute blocked native C server",
    }
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    sys.exit(not result.wasSuccessful())


if __name__ == "__main__":
    main()
