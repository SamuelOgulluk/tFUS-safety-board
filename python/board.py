"""STM32F401 safety board serial protocol v1, background link thread, and offline simulator.

Structure of this file:
1. Protocol constants (frame IDs, states, fault bits, inputs, MCP3208 channels).
2. `BoardProtocol` and `Decoder` — frame encoding/decoding, CRC32 check, and ADC unit conversion.
3. `BoardLink` — QThread reading telemetry and dispatching commands over serial or simulator.
4. `SimBoard` — offline firmware simulator driven by the console's simulated shot.
5. Module-level compatibility helpers (`encode`, `decode_status`, `volts`, `ports`, ...).
"""

import collections
import math
import random
import secrets
import struct
import threading
import time
import zlib

from PySide6.QtCore import QThread, Signal

# =============================================================================
# 1. Protocol v1 constants
# =============================================================================

SYNC = b"\xa5\x5a"
VERSION = 1
MAX_PAYLOAD = 128
BAUD = 115200
STATUS, SESSION, CONFIG, START, STOP, HEARTBEAT, CLEAR, ESTOP, PA_POWER = range(1, 10)
MSG_STATUS, ACK, ERROR, MSG_TR, MSG_RAILS, MSG_DETECT, MSG_CONDITIONS = 0x80, 0x81, 0x82, 0x83, 0x84, 0x85, 0x86
COMMANDS = {
    STATUS: "STATUS", SESSION: "SESSION", CONFIG: "CONFIG", START: "START", STOP: "STOP",
    HEARTBEAT: "HEARTBEAT", CLEAR: "CLEAR", ESTOP: "ESTOP", PA_POWER: "PA_POWER",
}
CONFIG_FIELDS = (
    "profile_id", "frequency_hz", "duration_us", "short_window_ms",
    "forward_peak_w", "reflected_peak_w", "short_average_w", "long_average_w",
    "mi_max", "isppa_max", "ispta_max", "host_timeout_ms",
)
CONFIG_FORMAT = "<IIII7fI"
CONDITION_NAMES = (
    "pwr5_ok", "hw_supply_ok", "wd_ok", "gain_j1_ok", "gain_j2_ok",
    "trx_cut_ok", "ov_ok", "config_ok", "clear_n", "armed",
)
F_STOP = 1 << 17
I_PA_REQ = 128      # Input flag: amplifier mains contactor requested by firmware
I_PA_READY = 256    # Input flag: mains contactor requested for at least PA_SETTLE_S
PA_SETTLE_S = 2.0
SIMULATOR = "Simulator"

STATES = ["BOOT", "SAFE", "PREPARING", "WAIT_ACK", "READY", "FIRING", "FAULT"]
STATE_TIPS = {
    "BOOT": "Building 10 s of quiet history before allowing anything.",
    "SAFE": "Outputs off, no configuration.",
    "PREPARING": "Configuration accepted, threshold DACs settling and read back.",
    "WAIT_ACK": "Thresholds checked, waiting for the physical arm key.",
    "READY": "Armed and configured, a START is accepted.",
    "FIRING": "Shot in progress, gate output enabled.",
    "FAULT": "Latched fault, outputs off until CLEAR.",
}
STATE_TONES = {
    "BOOT": "warn", "SAFE": "info", "PREPARING": "warn", "WAIT_ACK": "warn",
    "READY": "warn", "FIRING": "ok", "FAULT": "bad",
}

FAULTS = [
    ("HW_TRIP", "Over-voltage comparator tripped while ready or firing."),
    ("ARM_LOST", "Arm key released during the shot."),
    ("ADC_OVERRUN", "Internal ADC DMA overrun, or RMS sample saturated (code 4090 or more)."),
    ("ADC_STALE", "Internal ADC older than 1.5 ms, or MCP3208 older than 30 ms while configured."),
    ("HOST_LOST", "No PC heartbeat within the configured timeout."),
    ("PROTOCOL", "Malformed or unexpected command while configured."),
    ("RAIL", "5 V rail outside 4.75-5.25 V or 3.3 V outside 3.0-3.55 V while configured."),
    ("DAC", "Threshold DAC write failed, or MCP3208 readback off by more than the tolerance."),
    ("RANGE", "Range relay feedback differs from the requested range."),
    ("MEAN_SHORT", "Average power over the short window above its limit."),
    ("MEAN_LONG", "Average power over 10 s above its limit."),
    ("RMS_PEAK", "RMS power above the instantaneous ceiling during the shot."),
    ("GATE", "Gate output seen active outside a shot."),
    ("CAPTURE", "Gate edge capture lost or inconsistent."),
    ("UART", "Serial overrun, framing or noise error, or receive buffer full."),
    ("INTERNAL", "Internal check failed: non-finite value, dose bookkeeping or output mismatch."),
    ("TIMING", "Main loop or 1 ms tick late, or impossible gate on time."),
    ("STOP", "Emergency stop (ESTOP command) from the console, latched until CLEAR."),
    ("DETECTOR", "RMS detector stuck high or low, or fast comparator path blind."),
    ("STACK", "Firmware stack guard overwritten (stack overflow detected)."),
    ("INTEGRITY", "Critical config/calibration CRC mismatch or state invariant violated."),
    ("FLOW", "Mandatory main-loop execution step missed its deadline."),
    ("RESET", "Board booted after an uncommanded reset (watchdog, brownout, or software)."),
    ("RF_STUCK", "RF present without gate for more than 2 ms; amplifier mains contactor opened."),
]
INPUTS = [
    ("ARMED", "Physical arm key (SW2) closed."),
    ("OV", "Fast over-voltage comparator output."),
    ("RF_PRESENT", "Fast comparator sees RF on the line."),
    ("GATE_IN", "Gate requested by the generator."),
    ("GATE_OUT", "Gate passed to the amplifier."),
    ("RANGE1", "Range relay J1 feedback: sensitive range active."),
    ("RANGE2", "Range relay J2 feedback: sensitive range active."),
]

ADC_REF_V = 3.0
ADC_CODES = 4096
CHANNELS = [
    ("CH0", "RMS J1", "RMS detector, forward coupler output.", 1, None),
    ("CH1", "RMS J2", "RMS detector, reflected coupler output.", 1, None),
    ("CH2", "Thr J1 high", "J1 comparator high threshold (DAC readback).", 1, None),
    ("CH3", "Thr J1 low", "J1 comparator low threshold (DAC readback).", 1, None),
    ("CH4", "Thr J2 high", "J2 comparator high threshold (DAC readback).", 1, None),
    ("CH5", "Thr J2 low", "J2 comparator low threshold (DAC readback).", 1, None),
    ("CH6", "5 V rail", "5 V rail through a 1:2 divider; firmware window 4.75-5.25 V.", 2, (4.75, 5.25)),
    ("CH7", "3.3 V rail", "3.3 V rail through a 1:2 divider; firmware window 3.0-3.55 V.", 2, (3.0, 3.55)),
]
HISTORY_MS = 10000


# =============================================================================
# 2. Wire codec, ADC conversion, and stream decoder
# =============================================================================

class BoardProtocol:
    """Encodes/decodes STM32 protocol v1 frames and converts raw ADC counts to volts."""

    @staticmethod
    def encode(kind, seq, session, payload=b""):
        """Pack one wire frame with sync header, metadata, payload, and CRC32 trailer."""
        if len(payload) > MAX_PAYLOAD:
            raise ValueError("Payload too large")
        body = struct.pack("<BBHII", VERSION, kind, len(payload), seq & 0xFFFFFFFF, session & 0xFFFFFFFF) + payload
        return SYNC + body + struct.pack("<I", zlib.crc32(body))

    @staticmethod
    def decode_status(payload):
        """Unpack a 96-byte MSG_STATUS payload into a telemetry dictionary."""
        if len(payload) != 96:
            raise ValueError("Unexpected status size")
        words = struct.unpack_from("<10I", payload)
        floats = struct.unpack_from("<6f", payload, 40)
        tail = struct.unpack_from("<4I", payload, 80)
        status = dict(zip((
            "version", "state", "faults", "profile_id", "profile_flags", "profile_usable",
            "time_us", "inputs", "ranges", "config_digest",
        ), words))
        status.update(
            rms_w=floats[0:2],
            mean_w=floats[2:4],
            peak_w=floats[4:6],
            codes=struct.unpack_from("<8H", payload, 64),
            adc_age_us=tail[0],
            monitor_age_us=tail[1],
            history_ms=tail[2],
            configured=bool(tail[3]),
        )
        return status

    @staticmethod
    def pack_status(s):
        """Serialize a status dictionary back into the exact 96-byte firmware wire layout."""
        return (
            struct.pack(
                "<10I", 1, s["state"], s["faults"], s["profile_id"], s["profile_flags"], s["profile_usable"],
                s["time_us"] & 0xFFFFFFFF, s["inputs"], s["ranges"], s["config_digest"],
            )
            + struct.pack("<6f", *s["rms_w"], *s["mean_w"], *s["peak_w"])
            + struct.pack("<8H", *s["codes"])
            + struct.pack("<4I", s["adc_age_us"], s["monitor_age_us"], s["history_ms"], int(s["configured"]))
        )

    @staticmethod
    def decode_tr(payload):
        """Unpack a 20-byte MSG_TR MRI trigger report."""
        index, time_us, interval_us, rejected, dropped = struct.unpack("<5I", payload)
        return {
            "index": index,
            "time_us": time_us,
            "interval_us": interval_us,
            "rejected": rejected,
            "dropped": dropped,
        }

    @staticmethod
    def decode_reply(payload):
        """Unpack a 20-byte ACK/ERROR command reply."""
        command, result, digest, state, faults = struct.unpack("<5I", payload)
        return {"command": command, "ok": result == 0, "digest": digest, "state": state, "faults": faults}

    @staticmethod
    def decode_rails(payload):
        """Unpack a 28-byte MSG_RAILS diagnostic report (MCU-measured rails in mV)."""
        if len(payload) != 28:
            raise ValueError("Unexpected rails size")
        v = struct.unpack("<7I", payload)
        return {
            "bad_mask": v[0], "nucleo_vdda_mv": v[1], "v12_mv": v[2],
            "v6v5_mv": v[3], "v5_mv": v[4], "v3v3_mv": v[5], "age_us": v[6],
        }

    @staticmethod
    def pack_rails(bad_mask, nucleo_vdda_mv, v12_mv, v6v5_mv, v5_mv, v3v3_mv, age_us=0):
        """Serialize MCU-measured rail telemetry into the 28-byte MSG_RAILS wire layout."""
        return struct.pack("<7I", bad_mask, nucleo_vdda_mv, v12_mv, v6v5_mv, v5_mv, v3v3_mv, age_us)

    @staticmethod
    def decode_detect(payload):
        """Unpack a 12-byte MSG_DETECT RF-activity window diagnostic report (mV)."""
        if len(payload) != 12:
            raise ValueError("Unexpected detect size")
        v_det_hi_mv, half_window_mv, age_us = struct.unpack("<IiI", payload)
        return {"v_det_hi_mv": v_det_hi_mv, "half_window_mv": half_window_mv, "age_us": age_us}

    @staticmethod
    def pack_detect(v_det_hi_mv, half_window_mv, age_us=0):
        """Serialize RF detection threshold diagnostics into the 12-byte MSG_DETECT layout."""
        return struct.pack("<IiI", v_det_hi_mv, half_window_mv, age_us)

    @staticmethod
    def decode_conditions(payload):
        """Unpack a 12-byte MSG_CONDITIONS CLEAR_N hardware interlock mask."""
        if len(payload) != 12:
            raise ValueError("Unexpected conditions size")
        mask, changes, age_us = struct.unpack("<3I", payload)
        return {
            "ok_mask": mask,
            "changes": changes,
            "age_us": age_us,
            "ok": {name: bool(mask >> i & 1) for i, name in enumerate(CONDITION_NAMES)},
            "failed": [name for i, name in enumerate(CONDITION_NAMES[:8]) if not (mask >> i & 1)],
        }

    @staticmethod
    def pack_conditions(ok_mask, changes=0, age_us=0):
        """Serialize hardware CLEAR_N interlock conditions into the 12-byte MSG_CONDITIONS layout."""
        return struct.pack("<3I", ok_mask, changes, age_us)

    @staticmethod
    def config_from_gui(protocol, limits, *, profile_id, forward_peak_w, reflected_peak_w,
                        short_average_w, long_average_w, short_window_ms=100, host_timeout_ms=250):
        """Build a firmware CONFIG dictionary from GUI protocol/limits, converting ISPTA mW/cm2 -> W/cm2."""
        spec = limits["limits"]
        if spec["isppa"]["unit"].replace("²", "2") != "W/cm2":
            raise ValueError("Unsupported ISPPA unit")
        ispta_unit = spec["ispta"]["unit"].replace("²", "2")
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
            "host_timeout_ms": host_timeout_ms,
        }

    @staticmethod
    def pack_config(config):
        """Pack a firmware CONFIG dictionary into the exact 48-byte binary payload."""
        return struct.pack(CONFIG_FORMAT, *(config[key] for key in CONFIG_FIELDS))

    @staticmethod
    def volts(code):
        """Convert a 12-bit MCP3208 count into pin voltage (3.000 V reference)."""
        return code * ADC_REF_V / ADC_CODES

    @classmethod
    def channel_value(cls, index, code):
        """Convert an MCP3208 count into the scaled physical voltage for `CHANNELS[index]`."""
        return cls.volts(code) * CHANNELS[index][3]

    @staticmethod
    def state_name(state):
        """Return the human-readable firmware state name for an integer state code."""
        return STATES[state] if state < len(STATES) else f"? {state}"

    @staticmethod
    def fault_names(mask):
        """Return the list of active fault bit names from a 19-bit fault bitmask."""
        return [name for bit, (name, _) in enumerate(FAULTS) if mask >> bit & 1]

    @staticmethod
    def ports():
        """List available serial ports with ST-LINK virtual COM ports sorted first."""
        try:
            from serial.tools import list_ports
        except ImportError:
            return []
        found = sorted(
            list_ports.comports(),
            key=lambda p: ("stlink" not in (p.description or "").replace("-", "").lower(), p.device),
        )
        return [(p.device, p.description or p.device) for p in found]


class Decoder:
    """Resynchronizing byte-stream frame decoder; skips corrupted headers/CRCs and counts errors."""

    def __init__(self):
        """Initialize an empty receive buffer and zero error counter."""
        self.buffer = bytearray()
        self.errors = 0

    def feed(self, data):
        """Append incoming bytes and return all complete, CRC-verified `(kind, seq, sid, payload)` frames."""
        self.buffer.extend(data)
        frames = []
        while True:
            start = self.buffer.find(SYNC)
            if start < 0:
                self.buffer[:] = self.buffer[-1:] if self.buffer[-1:] == b"\xa5" else b""
                break
            del self.buffer[:start]
            if len(self.buffer) < 14:
                break
            version, kind, size, seq, sid = struct.unpack_from("<BBHII", self.buffer, 2)
            if version != VERSION or size > MAX_PAYLOAD:
                self.errors += 1
                del self.buffer[:1]
                continue
            end = 18 + size
            if len(self.buffer) < end:
                break
            body = bytes(self.buffer[2:14 + size])
            if zlib.crc32(body) != struct.unpack_from("<I", self.buffer, 14 + size)[0]:
                self.errors += 1
                del self.buffer[:1]
                continue
            frames.append((kind, seq, sid, bytes(self.buffer[14:14 + size])))
            del self.buffer[:end]
        return frames


# =============================================================================
# 3. Background serial / simulator worker thread
# =============================================================================

class BoardLink(QThread):
    """Reads protocol frames in a worker thread and emits Qt signals to the UI."""

    status = Signal(object)
    reply = Signal(object)
    tr = Signal(object)
    rails = Signal(object)
    detect = Signal(object)
    conditions = Signal(object)
    failed = Signal(str)

    def __init__(self, port):
        """Configure a link targeting serial port `port` (or `SIMULATOR`)."""
        super().__init__()
        self.port = port
        self.serial = None
        self.decoder = Decoder()
        self.session = secrets.randbits(32) or 1
        self.sequence = 0
        self.lock = threading.Lock()
        self.scene = {}
        self.frames = 0
        self.lost = 0
        self.last_seq = None

    def open(self):
        """Open either the offline SimBoard or a real pyserial port at 115200 8N1."""
        if self.port == SIMULATOR:
            return SimBoard(self)
        import serial
        return serial.Serial(self.port, BAUD, timeout=0.02, write_timeout=0.1)

    def run(self):
        """Main thread loop: open link, claim session, and dispatch decoded status/TR/reply frames."""
        try:
            self.serial = self.open()
            self.send(SESSION)
            self.send(STATUS)
            while not self.isInterruptionRequested():
                for kind, seq, sid, payload in self.decoder.feed(self.serial.read(256)):
                    self.count(seq)
                    if kind == MSG_STATUS and len(payload) == 96:
                        status = BoardProtocol.decode_status(payload)
                        status.update(seq=seq, sid=sid, received=time.monotonic())
                        self.status.emit(status)
                    elif kind == MSG_TR and len(payload) == 20:
                        tr = BoardProtocol.decode_tr(payload)
                        tr.update(received=time.monotonic())
                        self.tr.emit(tr)
                    elif kind == MSG_RAILS and len(payload) == 28:
                        info = BoardProtocol.decode_rails(payload)
                        info.update(received=time.monotonic())
                        self.rails.emit(info)
                    elif kind == MSG_DETECT and len(payload) == 12:
                        info = BoardProtocol.decode_detect(payload)
                        info.update(received=time.monotonic())
                        self.detect.emit(info)
                    elif kind == MSG_CONDITIONS and len(payload) == 12:
                        info = BoardProtocol.decode_conditions(payload)
                        info.update(received=time.monotonic())
                        self.conditions.emit(info)
                    elif kind in (ACK, ERROR) and len(payload) == 20:
                        self.reply.emit(BoardProtocol.decode_reply(payload))
        except Exception as err:
            if not self.isInterruptionRequested():
                self.failed.emit(f"{type(err).__name__}: {err}")
        finally:
            if self.serial is not None:
                self.serial.close()

    def count(self, seq):
        """Track total frames received and detect sequence-number gaps."""
        self.frames += 1
        if self.last_seq is not None:
            gap = (seq - self.last_seq) & 0xFFFFFFFF
            if 1 < gap < 1000:
                self.lost += gap - 1
        self.last_seq = seq

    def send(self, kind, payload=b""):
        """Thread-safely encode and transmit one command frame to the board."""
        with self.lock:
            if self.serial is None:
                return False
            self.sequence = (self.sequence + 1) & 0xFFFFFFFF
            frame = BoardProtocol.encode(kind, self.sequence, self.session, payload)
            return self.serial.write(frame) == len(frame)


# =============================================================================
# 4. Offline firmware simulator
# =============================================================================

class SimBoard:
    """Fake serial port mimicking the STM32 firmware for offline console and trigger testing."""

    PROFILE_ID = 1396789809
    RMS_A_MV = 89.566859
    RMS_B_MV = 15.333333
    RMS_ERROR_MV = 3.0
    POWER_GUARD = 1.1
    FLOOR_W = 0.001
    TIME_GUARD = 1.1

    def __init__(self, link):
        """Initialize simulator state in BOOT with 100 W worst-case initial dose history."""
        self.link = link
        self.t0 = time.monotonic()
        self.clock_offset = random.randrange(1 << 32)
        self.next_status = self.t0
        self.session = 0
        self.seq = 0
        self.out = bytearray()
        self.lock = threading.RLock()
        self.decoder = Decoder()
        self.state = 0
        self.faults = 0
        self.configured = False
        self.pa_req = False
        self.pa_on = 0.0
        self.last_phase = "STANDBY"
        self.bins = collections.deque([100.0] * 100, maxlen=100)
        self.forward = self.reflected = 0.0
        self.ceiling = 0.0
        self.inputs = 0
        self.tr_index = 0
        self.next_tr = self.t0 + 0.5
        self.last_tr = self.t0
        self.config_digest = 0
        self.status_count = 0
        self.cond_mask = 0
        self.cond_changes = 0

    def close(self):
        """No-op close hook matching pyserial's interface."""

    def write(self, data):
        """Decode and handle incoming command frames from the console."""
        with self.lock:
            for kind, _seq, sid, payload in self.decoder.feed(data):
                self.command(kind, sid, payload)
        return len(data)

    def read(self, size):
        """Block up to 20 ms advancing the simulation clock and return queued response bytes."""
        end = time.monotonic() + 0.02
        while not self.out and time.monotonic() < end:
            self.tick()
            time.sleep(0.005)
        with self.lock:
            self.tick()
            chunk = bytes(self.out[:size])
            del self.out[:size]
        return chunk

    def emit(self, kind, payload):
        """Queue one outbound protocol frame."""
        with self.lock:
            self.seq += 1
            self.out += BoardProtocol.encode(kind, self.seq, self.session, payload)

    def answer(self, command, ok):
        """Queue an ACK or ERROR reply for `command`."""
        self.emit(
            ACK if ok else ERROR,
            struct.pack("<5I", command, 0 if ok else 1, self.digest(), self.state, self.faults),
        )

    def digest(self):
        """Return the active config digest while configured, or 0 otherwise."""
        if not self.configured:
            return 0
        return self.config_digest or 0x5EB1C0DE

    def command(self, kind, sid, payload):
        """Apply one protocol command according to the firmware state machine rules."""
        if kind == STOP:
            self.configured = False
            if self.state not in (0, 6):
                self.state = 1
            self.answer(kind, True)
        elif kind == ESTOP:
            self.faults |= F_STOP
            self.pa_req = False
            self.configured, self.state = False, 6
            self.answer(kind, True)
        elif kind == STATUS:
            self.emit(MSG_STATUS, BoardProtocol.pack_status(self.snapshot()))
        elif kind == SESSION:
            ok = not payload and sid and not self.configured and self.state != 5
            if ok:
                self.session = sid
            self.answer(kind, ok)
        elif sid != self.session:
            self.answer(kind, False)
        elif kind == PA_POWER:
            on = payload == b"\x01"
            ok = payload in (b"\x00", b"\x01") and (not on or (self.state not in (5, 6) and not self.faults))
            if ok:
                if on and not self.pa_req:
                    self.pa_on = time.monotonic()
                self.pa_req = on
            self.answer(kind, ok)
        elif kind == CONFIG:
            ok = len(payload) == 48 and self.state == 1 and not self.faults
            if ok:
                vals = struct.unpack(CONFIG_FORMAT, payload)
                ok = vals[0] == self.PROFILE_ID
            if ok:
                self.config_digest = zlib.crc32(payload)
                self.configured = True
                self.state = 4
            self.answer(kind, ok)
        elif kind == START:
            ok = (
                len(payload) == 4
                and self.state == 4
                and self.configured
                and struct.unpack("<I", payload)[0] == self.digest()
            )
            if ok:
                self.state = 5
            self.answer(kind, ok)
        elif kind == CLEAR:
            ok = self.state == 6 and not self.inputs & 0b11110
            if ok:
                self.faults = 0
                self.configured = False
                self.config_digest = 0
                self.state = 1
            self.answer(kind, ok)
        else:
            self.answer(kind, kind == HEARTBEAT)

    def tick(self):
        """Emit 10 Hz status/conditions frames, 1 Hz rails/detect diagnostics, and MRI TR edges."""
        now = time.monotonic()
        if now < self.next_status:
            return
        with self.lock:
            self.next_status = max(self.next_status + 0.1, now - 0.1)
            self.step(now)
            self.emit(MSG_STATUS, BoardProtocol.pack_status(self.snapshot()))
            self.emit_diagnostics()
            self.emit_tr(now)

    def emit_diagnostics(self):
        """Emit MSG_CONDITIONS at 10 Hz and MSG_RAILS / MSG_DETECT at 1 Hz (matching main.c)."""
        ov_ok = not (self.inputs & 2)
        armed = bool(self.inputs & 1)
        cfg_ok = self.configured and self.state in (3, 4, 5)
        wd_ok = self.state != 6
        clear_n = wd_ok and ov_ok and cfg_ok
        mask = (
            (1 << 0)                          # pwr5_ok
            | (1 << 1)                        # hw_supply_ok
            | ((1 << 2) if wd_ok else 0)      # wd_ok
            | (1 << 3)                        # gain_j1_ok
            | (1 << 4)                        # gain_j2_ok
            | (1 << 5)                        # trx_cut_ok
            | ((1 << 6) if ov_ok else 0)      # ov_ok
            | ((1 << 7) if cfg_ok else 0)     # config_ok
            | ((1 << 8) if clear_n else 0)    # clear_n
            | ((1 << 9) if armed else 0)      # armed
        )
        if mask != self.cond_mask:
            self.cond_mask = mask
            self.cond_changes += 1
        self.emit(MSG_CONDITIONS, BoardProtocol.pack_conditions(mask, self.cond_changes, 0))

        self.status_count += 1
        if self.status_count >= 10:
            self.status_count = 0
            self.emit(
                MSG_RAILS,
                BoardProtocol.pack_rails(
                    0,
                    round(3300 + random.gauss(0, 4)),
                    round(12040 + random.gauss(0, 15)),
                    round(6510 + random.gauss(0, 8)),
                    round(5025 + random.gauss(0, 5)),
                    round(3305 + random.gauss(0, 4)),
                    0,
                ),
            )
            v_det_hi_mv = round(1336 + random.gauss(0, 2))
            self.emit(MSG_DETECT, BoardProtocol.pack_detect(v_det_hi_mv, v_det_hi_mv - 1250, 0))

    def emit_tr(self, now):
        """Emit simulated MRI TR edges at the console's TR period."""
        period = max(float(self.link.scene.get("tr_s", 2) or 2), 0.05)
        while now >= self.next_tr:
            interval = 0 if self.tr_index == 0 else round(1e6 * (now - self.last_tr))
            self.emit(
                MSG_TR,
                struct.pack("<5I", self.tr_index, round(1e6 * (now - self.t0)) & 0xFFFFFFFF, interval, 0, 0),
            )
            self.tr_index += 1
            self.last_tr = now
            self.next_tr += period

    def step(self, now):
        """Advance simulated board state, RF power readings, and 10 s dose history."""
        scene = self.link.scene
        phase = scene.get("phase", "STANDBY")
        drive_w = scene.get("drive_w", 0.0)
        duty = min(max(scene.get("duty", 0.0), 0.0), 1.0)
        if phase != self.last_phase:
            if phase == "CUT" and self.state in (4, 5):
                self.faults |= 1
                self.configured, self.state = False, 6
            elif self.state not in (0, 6):
                if phase == "ARMED":
                    self.configured, self.state = True, 4
                elif phase == "FIRING" and self.state in (1, 4):
                    self.configured, self.state = True, 5
                elif self.state in (4, 5):
                    self.configured, self.state = False, 1
            self.last_phase = phase
        firing = self.state == 5
        pulse = firing and random.random() < duty
        self.forward = max(drive_w * random.gauss(1, 0.01), 0.0) if pulse else 0.0
        self.reflected = 0.04 * self.forward
        armed = phase in ("ARMED", "FIRING")
        sensitive = self.configured and drive_w < 10
        self.inputs = (
            (1 if armed else 0) | (4 if pulse else 0) | (8 if pulse else 0) | (16 if pulse else 0)
            | (96 if sensitive else 0)
        )
        self.ceiling = max(1.3 * drive_w, 1.0) if self.configured else 0.0
        self.bins.append(self.ceiling * duty * self.TIME_GUARD if firing else 0.0)
        elapsed = now - self.t0
        if self.state == 0 and elapsed >= 10.5:
            self.state = 1

    def code(self, mv):
        """Convert a simulated pin millivolt level into a clamped 12-bit ADC count."""
        return max(0, min(4095, round(mv / 1000 / ADC_REF_V * ADC_CODES)))

    def rms_upper(self, mv):
        """Compute the conservative firmware RMS upper-bound power estimate (W) from mV."""
        v = max(mv - self.RMS_B_MV + self.RMS_ERROR_MV, 0.0) / self.RMS_A_MV
        return max(v * v * self.POWER_GUARD, self.FLOOR_W)

    def pa_flags(self, now):
        """Return the amplifier mains request/ready input bits."""
        if not self.pa_req:
            return 0
        return I_PA_REQ | (I_PA_READY if now - self.pa_on >= PA_SETTLE_S else 0)

    def snapshot(self):
        """Generate one realistic noisy status dictionary matching the firmware layout."""
        now = time.monotonic()
        elapsed = now - self.t0
        mv = [self.RMS_A_MV * math.sqrt(p) + self.RMS_B_MV + random.gauss(0, 0.6) for p in (self.forward, self.reflected)]
        span = 1.25 + 0.08 * math.sqrt(self.ceiling) if self.configured else 1.282619
        low = 1.25 - 0.08 * math.sqrt(self.ceiling) if self.configured else 0.075849
        rails = [5.03 + random.gauss(0, 0.004), 3.305 + random.gauss(0, 0.003)]
        pins = [mv[0], mv[1], span * 1000, low * 1000, span * 1000, low * 1000, rails[0] * 500, rails[1] * 500]
        return {
            "state": self.state,
            "faults": self.faults,
            "profile_id": self.PROFILE_ID,
            "profile_flags": 2,
            "profile_usable": 1,
            "time_us": self.clock_offset + int(elapsed * 1e6),
            "inputs": self.inputs | self.pa_flags(now),
            "ranges": 3 if self.inputs & 96 else 0,
            "config_digest": self.digest(),
            "rms_w": [self.rms_upper(m) for m in mv],
            "mean_w": [self.bins[-1], sum(self.bins) / len(self.bins)],
            "peak_w": [self.ceiling, 0.3 * self.ceiling],
            "codes": [self.code(p + random.gauss(0, 0.4)) for p in pins],
            "adc_age_us": random.randint(80, 520),
            "monitor_age_us": random.randint(800, 9000),
            "history_ms": min(HISTORY_MS, int(elapsed * 1000)),
            "configured": self.configured,
        }


# =============================================================================
# 5. Module-level compatibility helpers
# =============================================================================

encode = BoardProtocol.encode
decode_status = BoardProtocol.decode_status
pack_status = BoardProtocol.pack_status
decode_tr = BoardProtocol.decode_tr
decode_reply = BoardProtocol.decode_reply
decode_rails = BoardProtocol.decode_rails
pack_rails = BoardProtocol.pack_rails
decode_detect = BoardProtocol.decode_detect
pack_detect = BoardProtocol.pack_detect
decode_conditions = BoardProtocol.decode_conditions
pack_conditions = BoardProtocol.pack_conditions
config_from_gui = BoardProtocol.config_from_gui
pack_config = BoardProtocol.pack_config
volts = BoardProtocol.volts
channel_value = BoardProtocol.channel_value
state_name = BoardProtocol.state_name
fault_names = BoardProtocol.fault_names
ports = BoardProtocol.ports
