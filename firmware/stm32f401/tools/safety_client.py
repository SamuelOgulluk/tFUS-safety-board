"""Binary serial protocol v1 codec and host adapter for the STM32F401 safety board.

Structure of this file:
1. Protocol v1 constants (framing, command/message IDs, layouts, fault names).
2. `encode`, `Decoder`, and `decode_status` — CRC32 framing and telemetry decoding.
3. `config_from_gui` — unit-converting adapter from `GUI_tfus` protocols/limits.
4. `SafetyClient` — thread-safe host client (receive thread never sends autonomous
   heartbeats; the supervising UI loop must call `renew()` at >= 20 Hz).
5. CLI entry point for bench monitoring/control.
"""

from __future__ import annotations

import argparse
import collections
import json
import secrets
import struct
import threading
import time
import zlib

# =============================================================================
# 1. Protocol v1 constants (must match `include/wire.h` and `PROTOCOL.md`)
# =============================================================================

SYNC = b"\xa5\x5a"
VERSION = 1
MAX_PAYLOAD = 128
FRAME_HEADER_SIZE = 14
FRAME_OVERHEAD_SIZE = 18
STATUS_PAYLOAD_SIZE = 96
REPLY_PAYLOAD_SIZE = 20
TR_PAYLOAD_SIZE = 20
RAILS_PAYLOAD_SIZE = 28
DETECT_PAYLOAD_SIZE = 12
CONDITIONS_PAYLOAD_SIZE = 12

DEFAULT_BAUD = 115200
DEFAULT_HOST_TIMEOUT_MS = 250
HEARTBEAT_MIN_INTERVAL_S = 0.045
SERIAL_READ_CHUNK = 256

# Commands (PC -> board)
STATUS, SESSION, CONFIG, START, STOP, HEARTBEAT, CLEAR, ESTOP, PA_POWER = range(1, 10)

# Messages (board -> PC)
MSG_STATUS = 0x80
ACK = 0x81
ERROR = 0x82
MSG_TR = 0x83
MSG_RAILS = 0x84
MSG_DETECT = 0x85
MSG_CONDITIONS = 0x86

# Input status flags appended by `app_status()` for the PA mains contactor
INPUT_PA_REQUESTED = 128
INPUT_PA_READY = 256
PROFILE_FLAG_QUALIFIED = 1

CONDITION_NAMES = (
    "pwr5_ok", "hw_supply_ok", "wd_ok", "gain_j1_ok", "gain_j2_ok",
    "trx_cut_ok", "ov_ok", "config_ok", "clear_n", "armed",
)
TR_FIELDS = ("index", "mcu_time_us", "interval_us", "rejected", "dropped")
CONFIG_FIELDS = (
    "profile_id", "frequency_hz", "duration_us", "short_window_ms",
    "forward_peak_w", "reflected_peak_w", "short_average_w", "long_average_w",
    "mi_max", "isppa_max", "ispta_max", "host_timeout_ms",
)
CONFIG_FORMAT = "<IIII7fI"
ADC_MONITOR_CHANNELS = (
    "rms_j1", "rms_j2",
    "threshold_j1_hi", "threshold_j1_lo",
    "threshold_j2_hi", "threshold_j2_lo",
    "rail_5v_div2", "rail_3v3_div2",
)
STATUS_HEADER_FIELDS = (
    "version", "state", "faults", "profile_id", "profile_flags",
    "profile_usable", "time_us", "inputs", "ranges", "config_digest",
)
FAULT_NAMES = (
    "HW_TRIP", "ARM_LOST", "ADC_OVERRUN", "ADC_STALE", "HOST_LOST", "PROTOCOL",
    "RAIL", "DAC", "RANGE", "MEAN_SHORT", "MEAN_LONG", "RMS_PEAK",
    "GATE", "CAPTURE", "UART", "INTERNAL", "TIMING", "STOP",
    "DETECTOR", "STACK", "INTEGRITY", "FLOW", "RESET", "RF_STUCK",
)


# =============================================================================
# 2. Frame encoder, streaming decoder, and status payload parser
# =============================================================================

def encode(kind: int, seq: int, session: int, payload: bytes = b"") -> bytes:
    """Encode a protocol v1 binary frame with sync bytes and trailing ISO-HDLC CRC32."""
    if len(payload) > MAX_PAYLOAD:
        raise ValueError("Payload too large")

    body = struct.pack(
        "<BBHII",
        VERSION,
        kind,
        len(payload),
        seq & 0xFFFFFFFF,
        session & 0xFFFFFFFF,
    ) + payload
    return SYNC + body + struct.pack("<I", zlib.crc32(body))


class Decoder:
    """Incremental byte-stream decoder for protocol v1 frames with automatic resync."""

    def __init__(self):
        """Initialize an empty receive buffer and error counter."""
        self.buffer = bytearray()
        self.errors = 0

    def feed(self, data: bytes):
        """Append incoming bytes and return a list of `(kind, seq, session, payload)` tuples."""
        self.buffer.extend(data)
        frames = []

        while True:
            sync_pos = self.buffer.find(SYNC)
            if sync_pos < 0:
                # Keep a trailing 0xA5 in case 0x5A arrives in the next read chunk.
                self.buffer[:] = self.buffer[-1:] if self.buffer[-1:] == SYNC[:1] else b""
                break
            if sync_pos > 0:
                del self.buffer[:sync_pos]

            if len(self.buffer) < FRAME_HEADER_SIZE:
                break

            version, kind, payload_len, seq, sid = struct.unpack_from("<BBHII", self.buffer, 2)
            if version != VERSION or payload_len > MAX_PAYLOAD:
                self.errors += 1
                del self.buffer[:1]
                continue

            frame_end = FRAME_OVERHEAD_SIZE + payload_len
            if len(self.buffer) < frame_end:
                break

            body_end = FRAME_HEADER_SIZE + payload_len
            body = bytes(self.buffer[2:body_end])
            expected_crc = struct.unpack_from("<I", self.buffer, body_end)[0]
            if zlib.crc32(body) != expected_crc:
                self.errors += 1
                del self.buffer[:1]
                continue

            payload = bytes(self.buffer[FRAME_HEADER_SIZE:body_end])
            frames.append((kind, seq, sid, payload))
            del self.buffer[:frame_end]

        return frames


def decode_status(payload: bytes) -> dict:
    """Decode a 96-byte `MSG_STATUS` payload into a structured telemetry dictionary."""
    if len(payload) != STATUS_PAYLOAD_SIZE:
        raise ValueError("Unexpected status size")

    words = struct.unpack_from("<10I", payload, 0)
    floats = struct.unpack_from("<6f", payload, 40)
    raw_adc = struct.unpack_from("<8H", payload, 64)
    tail = struct.unpack_from("<4I", payload, 80)

    usable = bool(words[5])
    inputs = words[7]

    result = dict(zip(STATUS_HEADER_FIELDS, words))
    result.update({
        "measurement_valid": usable,
        "pa_power_requested": bool(inputs & INPUT_PA_REQUESTED),
        "pa_power_ready": bool(inputs & INPUT_PA_READY),
        "rms_upper_w": floats[:2] if usable else (None, None),
        "mean_upper_w": floats[2:4] if usable else (None, None),
        "peak_limits_w": floats[4:6],
        "adc_monitor": raw_adc,
        "adc_monitor_counts": dict(zip(ADC_MONITOR_CHANNELS, raw_adc)),
        "adc_age_us": tail[0],
        "monitor_age_us": tail[1],
        "history_ms": tail[2],
        "configured": bool(tail[3]),
    })
    return result


# =============================================================================
# 3. GUI_tfus configuration adapter
# =============================================================================

def config_from_gui(
    protocol: dict,
    limits: dict,
    *,
    profile_id: int,
    forward_peak_w: float,
    reflected_peak_w: float,
    short_average_w: float,
    long_average_w: float,
    short_window_ms: int = 100,
) -> dict:
    """Convert `GUI_tfus` protocol/FDA limits (MHz, s, mW/cm^2) to firmware `fw_config` units.

    Note: electrical power bounds still require actual bench calibration; this helper
    does not turn diagnostic water limits into validated transcranial limits.
    """
    spec = limits["limits"]
    isppa_unit = spec["isppa"]["unit"].replace("²", "2")
    ispta_unit = spec["ispta"]["unit"].replace("²", "2")

    if isppa_unit != "W/cm2":
        raise ValueError("Unsupported ISPPA unit")
    if ispta_unit == "mW/cm2":
        ispta_w_cm2 = float(spec["ispta"]["max"]) / 1000.0
    elif ispta_unit == "W/cm2":
        ispta_w_cm2 = float(spec["ispta"]["max"])
    else:
        raise ValueError("Unsupported ISPTA unit")

    return {
        "profile_id": profile_id,
        "frequency_hz": round(float(protocol["f0_mhz"]) * 1e6),
        "duration_us": round(float(protocol["duration_s"]) * 1e6),
        "short_window_ms": short_window_ms,
        "forward_peak_w": forward_peak_w,
        "reflected_peak_w": reflected_peak_w,
        "short_average_w": short_average_w,
        "long_average_w": long_average_w,
        "mi_max": float(spec["mi"]["max"]),
        "isppa_max": float(spec["isppa"]["max"]),
        "ispta_max": ispta_w_cm2,
        "host_timeout_ms": DEFAULT_HOST_TIMEOUT_MS,
    }


# =============================================================================
# 4. SafetyClient (threaded serial host adapter)
# =============================================================================

class SafetyClient:
    """Host client communicating with the STM32F401 safety board over protocol v1.

    The background thread only decodes incoming telemetry and replies. It never
    sends heartbeats on its own: a frozen UI must stop calling `renew()` so the
    board cuts RF after `host_timeout_ms`.
    """

    def __init__(self, port: str, *, allow_bench: bool = False, serial_instance=None):
        """Open the serial port (or bind `serial_instance`), start the reader, and open a session."""
        if serial_instance is None:
            import serial
            serial_instance = serial.Serial(port, DEFAULT_BAUD, timeout=0.02, write_timeout=0.1)

        self.serial = serial_instance
        self.allow_bench = allow_bench
        self.session = secrets.randbits(32) or 1
        self.sequence = 0

        self._send_lock = threading.Lock()
        self._request_lock = threading.Lock()
        self._cv = threading.Condition()
        self._replies = collections.deque(maxlen=64)
        self._tr = collections.deque(maxlen=256)

        self.latest = None
        self.rails = None
        self.detect = None
        self.conditions = None
        self.status_at = 0.0
        self.error = None
        self._last_renew = 0.0
        self._closing = False

        self._reader = threading.Thread(
            target=self._receive,
            name="safety-serial-reader",
            daemon=True,
        )
        self._reader.start()
        self.request(SESSION)

    def _send(self, kind: int, payload: bytes = b""):
        """Increment the sequence number and write one encoded frame to the serial link."""
        with self._send_lock:
            self.sequence = (self.sequence + 1) & 0xFFFFFFFF
            frame = encode(kind, self.sequence, self.session, payload)
            if self.serial.write(frame) != len(frame):
                raise IOError("Partial serial write")

    def _dispatch_frame(self, kind: int, payload: bytes):
        """Decode one received frame belonging to the active session under `self._cv`."""
        now = time.monotonic()
        if kind == MSG_STATUS:
            self.latest = decode_status(payload)
            self.status_at = now
        elif kind == MSG_TR and len(payload) == TR_PAYLOAD_SIZE:
            self._tr.append(dict(zip(TR_FIELDS, struct.unpack("<5I", payload)), pc_time=now))
        elif kind == MSG_RAILS and len(payload) == RAILS_PAYLOAD_SIZE:
            vals = struct.unpack("<7I", payload)
            self.rails = {
                "bad_mask": vals[0],
                "nucleo_vdda_mv": vals[1],
                "v12_mv": vals[2],
                "v6v5_mv": vals[3],
                "v5_mv": vals[4],
                "v3v3_mv": vals[5],
                "age_us": vals[6],
                "pc_time": now,
            }
        elif kind == MSG_DETECT and len(payload) == DETECT_PAYLOAD_SIZE:
            vals = struct.unpack("<IiI", payload)
            self.detect = {
                "v_det_hi_mv": vals[0],
                "half_window_mv": vals[1],
                "age_us": vals[2],
                "pc_time": now,
            }
        elif kind == MSG_CONDITIONS and len(payload) == CONDITIONS_PAYLOAD_SIZE:
            mask, changes, age_us = struct.unpack("<3I", payload)
            self.conditions = {
                "ok_mask": mask,
                "changes": changes,
                "age_us": age_us,
                "ok": {name: bool((mask >> bit) & 1) for bit, name in enumerate(CONDITION_NAMES)},
                "failed": [
                    name for bit, name in enumerate(CONDITION_NAMES[:8])
                    if not ((mask >> bit) & 1)
                ],
                "pc_time": now,
            }
        elif kind in (ACK, ERROR) and len(payload) == REPLY_PAYLOAD_SIZE:
            command, result, digest, state, faults = struct.unpack("<5I", payload)
            if command != HEARTBEAT:
                self._replies.append((command, result, digest, state, faults))

    def _receive(self):
        """Background receive loop feeding bytes into `Decoder` and waking waiters."""
        decoder = Decoder()
        try:
            while not self._closing:
                data = self.serial.read(SERIAL_READ_CHUNK)
                for kind, _seq, sid, payload in decoder.feed(data):
                    if sid != self.session:
                        continue
                    with self._cv:
                        self._dispatch_frame(kind, payload)
                        self._cv.notify_all()
        except Exception as exc:
            if not self._closing:
                self.error = exc

    def tr_events(self) -> list[dict]:
        """Return and clear queued MRI TR trigger reports (monitoring only)."""
        with self._cv:
            events = list(self._tr)
            self._tr.clear()
        return events

    def renew(self):
        """Send a heartbeat at most every 45 ms when called from the supervising UI loop."""
        if self.error:
            raise IOError("Serial reader failed") from self.error
        now = time.monotonic()
        if (now - self._last_renew) >= HEARTBEAT_MIN_INTERVAL_S:
            self._send(HEARTBEAT)
            self._last_renew = now

    def request(self, command: int, payload: bytes = b"", timeout: float = 0.2):
        """Send `command` and wait up to `timeout` s for a matching `ACK`/`ERROR` reply."""
        with self._request_lock:
            self._send(command, payload)
            deadline = time.monotonic() + timeout
            with self._cv:
                while time.monotonic() < deadline:
                    for item in tuple(self._replies):
                        if item[0] == command:
                            self._replies.remove(item)
                            if item[1]:
                                raise RuntimeError(
                                    f"Command {command} rejected; state={item[3]}, faults=0x{item[4]:x}"
                                )
                            return item
                    if self.error:
                        raise IOError("Serial link failed") from self.error
                    remaining = max(0.0, deadline - time.monotonic())
                    self._cv.wait(min(0.02, remaining))
            raise TimeoutError(f"No reply to command {command}; no automatic retry")

    def status(self, timeout: float = 0.2) -> dict:
        """Request a fresh `MSG_STATUS` snapshot from the board."""
        before = time.monotonic()
        self._send(STATUS)
        with self._cv:
            deadline = before + timeout
            while self.status_at < before and time.monotonic() < deadline:
                self._cv.wait(0.02)
            if self.status_at < before:
                raise TimeoutError("No fresh board status")
            return dict(self.latest)

    def configure(self, config: dict) -> int:
        """Validate profile usability and send `CMD_CONFIG`, returning the confirmed digest."""
        self.renew()
        status = self.status()
        if not status["profile_usable"]:
            raise RuntimeError("Firmware profile does not permit operation")
        if not (status["profile_flags"] & PROFILE_FLAG_QUALIFIED) and not self.allow_bench:
            raise RuntimeError("Synthetic bench profile: explicit allow_bench required")
        if config["profile_id"] != status["profile_id"]:
            raise ValueError("Wrong calibration profile")

        payload = struct.pack(CONFIG_FORMAT, *(config[key] for key in CONFIG_FIELDS))
        return self.request(CONFIG, payload)[2]

    def start(self, digest: int):
        """Send `CMD_START` for the configuration `digest` (requires physical `READY`)."""
        self.renew()
        return self.request(START, struct.pack("<I", digest))

    def stop(self):
        """Send `CMD_STOP` to drop RF permits and return to `SAFE`."""
        return self.request(STOP)

    def emergency_stop(self):
        """Send `CMD_ESTOP` (latched `F_STOP` fault until `clear_fault()`)."""
        return self.request(ESTOP)

    def clear_fault(self):
        """Send `CMD_CLEAR` to clear latched faults once hardware is quiet."""
        return self.request(CLEAR)

    def pa_power(self, on: bool):
        """Close (`True`) or open (`False`) the RF amplifier mains contactor via `PA_PWR_REQ`."""
        return self.request(PA_POWER, b"\x01" if on else b"\x00")

    def close(self):
        """Send a best-effort `STOP`, stop the reader thread, and close the serial port."""
        if self._closing:
            return
        try:
            self._send(STOP)
        except Exception:
            pass
        self._closing = True
        self._reader.join(timeout=0.5)
        self.serial.close()

    def __enter__(self):
        """Support context-manager usage (`with SafetyClient(...) as client:`)."""
        return self

    def __exit__(self, *exc):
        """Ensure the board receives `STOP` and the serial link closes on context exit."""
        self.close()


# =============================================================================
# 5. CLI entry point
# =============================================================================

def main():
    """Monitor or drive a connected safety board (monitors only unless `--start` is passed)."""
    parser = argparse.ArgumentParser(
        description="STM32 safety adapter: monitor by default; never starts without --start and physical ACK."
    )
    parser.add_argument("--port", required=True, help="Serial port (e.g. COM5 or /dev/ttyACM0).")
    parser.add_argument("--config", help="Optional JSON configuration file to push on SAFE.")
    parser.add_argument("--bench", action="store_true", help="Explicitly allow synthetic bench profiles.")
    parser.add_argument("--start", action="store_true", help="Issue START once board reaches READY.")
    parser.add_argument("--seconds", type=float, default=30.0, help="Run duration [s].")
    args = parser.parse_args()

    if args.start and not args.config:
        parser.error("--start requires --config")

    with SafetyClient(args.port, allow_bench=args.bench) as client:
        deadline = time.monotonic() + args.seconds
        digest = None
        started = False
        next_print = 0.0

        while time.monotonic() < deadline:
            client.renew()
            status = client.status()
            if status["faults"]:
                raise RuntimeError(f"Board fault 0x{status['faults']:x}; stopped")
            if args.config and digest is None and status["state"] == 1:
                cfg = json.loads(open(args.config, encoding="utf-8-sig").read())
                digest = client.configure(cfg)
            if args.start and digest is not None and status["state"] == 4 and not started:
                client.start(digest)
                started = True
            if started and status["state"] == 1:
                break
            if time.monotonic() >= next_print:
                print(json.dumps(status), flush=True)
                next_print = time.monotonic() + 0.2
            time.sleep(0.02)


if __name__ == "__main__":
    main()
