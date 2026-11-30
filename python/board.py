"""Link to the STM32F401 safety board: protocol v1 of circuit_safety/firmware/stm32f401/PROTOCOL.md, read only."""

import collections
import math
import random
import secrets
import struct
import threading
import time
import zlib

from PySide6.QtCore import QThread, Signal

SYNC = b"\xa5\x5a"
VERSION = 1
MAX_PAYLOAD = 128
BAUD = 115200
STATUS, SESSION, CONFIG, START, STOP, HEARTBEAT, CLEAR, ESTOP, PA_POWER = range(1, 10)
MSG_STATUS, ACK, ERROR, MSG_TR = 0x80, 0x81, 0x82, 0x83
COMMANDS = {STATUS: "STATUS", SESSION: "SESSION", CONFIG: "CONFIG", START: "START", STOP: "STOP",
            HEARTBEAT: "HEARTBEAT", CLEAR: "CLEAR", ESTOP: "ESTOP", PA_POWER: "PA_POWER"}
F_STOP = 1 << 17
I_PA_REQ = 128     # input flags added by the firmware: mains contactor requested, and requested for at least 2 s
I_PA_READY = 256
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
STATE_TONES = {"BOOT": "warn", "SAFE": "info", "PREPARING": "warn", "WAIT_ACK": "warn", "READY": "warn",
               "FIRING": "ok", "FAULT": "bad"}

FAULTS = [
    ("HW_TRIP", "Over-voltage comparator tripped while ready or firing."),
    ("ARM_LOST", "Arm key released during the shot."),
    ("ADC_OVERRUN", "Internal ADC DMA overrun, or RMS sample saturated (code 4090 or more)."),
    ("ADC_STALE", "Internal ADC older than 1.5 ms, or MCP3208 older than 30 ms while configured."),
    ("HOST_LOST", "No PC heartbeat within the configured timeout."),
    ("PROTOCOL", "Malformed or unexpected command while configured."),
    ("RAIL", "5 V rail outside 4.75-5.25 V or 3.3 V outside 3.1-3.5 V while configured."),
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
    ("CH7", "3.3 V rail", "3.3 V rail through a 1:2 divider; firmware window 3.1-3.5 V.", 2, (3.1, 3.5)),
]
HISTORY_MS = 10000


def encode(kind, seq, session, payload=b""):
    if len(payload) > MAX_PAYLOAD:
        raise ValueError("Payload too large")
    body = struct.pack("<BBHII", VERSION, kind, len(payload), seq & 0xFFFFFFFF, session & 0xFFFFFFFF) + payload
    return SYNC + body + struct.pack("<I", zlib.crc32(body))


class Decoder:
    """Resynchronising frame decoder; bad version, length or CRC skip one byte and count an error."""

    def __init__(self):
        self.buffer = bytearray()
        self.errors = 0

    def feed(self, data):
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


def decode_status(payload):
    if len(payload) != 96:
        raise ValueError("Unexpected status size")
    words = struct.unpack_from("<10I", payload)
    floats = struct.unpack_from("<6f", payload, 40)
    tail = struct.unpack_from("<4I", payload, 80)
    status = dict(zip(("version", "state", "faults", "profile_id", "profile_flags", "profile_usable", "time_us",
                       "inputs", "ranges", "config_digest"), words))
    status.update(rms_w=floats[0:2], mean_w=floats[2:4], peak_w=floats[4:6],
                  codes=struct.unpack_from("<8H", payload, 64), adc_age_us=tail[0], monitor_age_us=tail[1],
                  history_ms=tail[2], configured=bool(tail[3]))
    return status


def pack_status(s):
    return (struct.pack("<10I", 1, s["state"], s["faults"], s["profile_id"], s["profile_flags"], s["profile_usable"],
                        s["time_us"] & 0xFFFFFFFF, s["inputs"], s["ranges"], s["config_digest"])
            + struct.pack("<6f", *s["rms_w"], *s["mean_w"], *s["peak_w"]) + struct.pack("<8H", *s["codes"])
            + struct.pack("<4I", s["adc_age_us"], s["monitor_age_us"], s["history_ms"], int(s["configured"])))


def decode_tr(payload):
    """MRI TR trigger report: edge number, board time (us), interval since the previous edge (us), rejected, dropped."""
    index, time_us, interval_us, rejected, dropped = struct.unpack("<5I", payload)
    return {"index": index, "time_us": time_us, "interval_us": interval_us, "rejected": rejected, "dropped": dropped}


def decode_reply(payload):
    command, result, digest, state, faults = struct.unpack("<5I", payload)
    return {"command": command, "ok": result == 0, "digest": digest, "state": state, "faults": faults}


def volts(code):
    """Voltage on the MCP3208 pin, nominal 3.000 V reference."""
    return code * ADC_REF_V / ADC_CODES


def channel_value(index, code):
    return volts(code) * CHANNELS[index][3]


def state_name(state):
    return STATES[state] if state < len(STATES) else f"? {state}"


def fault_names(mask):
    return [name for bit, (name, _) in enumerate(FAULTS) if mask >> bit & 1]


def ports():
    """Serial ports, the ST-LINK virtual COM port first."""
    try:
        from serial.tools import list_ports
    except ImportError:
        return []
    found = sorted(list_ports.comports(), key=lambda p: ("stlink" not in (p.description or "").replace("-", "").lower(), p.device))
    return [(p.device, p.description or p.device) for p in found]


class BoardLink(QThread):
    """Reads frames off the serial port and emits them; commands are written from the interface thread."""
    status = Signal(object)
    reply = Signal(object)
    tr = Signal(object)
    failed = Signal(str)

    def __init__(self, port):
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
        if self.port == SIMULATOR:
            return SimBoard(self)
        import serial
        return serial.Serial(self.port, BAUD, timeout=0.02, write_timeout=0.1)

    def run(self):
        try:
            self.serial = self.open()
            self.send(SESSION)
            self.send(STATUS)
            while not self.isInterruptionRequested():
                for kind, seq, sid, payload in self.decoder.feed(self.serial.read(256)):
                    self.count(seq)
                    if kind == MSG_STATUS and len(payload) == 96:
                        status = decode_status(payload)
                        status.update(seq=seq, sid=sid, received=time.monotonic())
                        self.status.emit(status)
                    elif kind == MSG_TR and len(payload) == 20:
                        tr = decode_tr(payload)
                        tr.update(received=time.monotonic())
                        self.tr.emit(tr)
                    elif kind in (ACK, ERROR) and len(payload) == 20:
                        self.reply.emit(decode_reply(payload))
        except Exception as err:
            if not self.isInterruptionRequested():
                self.failed.emit(f"{type(err).__name__}: {err}")
        finally:
            if self.serial is not None:
                self.serial.close()

    def count(self, seq):
        self.frames += 1
        if self.last_seq is not None:
            gap = (seq - self.last_seq) & 0xFFFFFFFF
            if 1 < gap < 1000:
                self.lost += gap - 1
        self.last_seq = seq

    def send(self, kind, payload=b""):
        with self.lock:
            if self.serial is None:
                return False
            self.sequence = (self.sequence + 1) & 0xFFFFFFFF
            frame = encode(kind, self.sequence, self.session, payload)
            return self.serial.write(frame) == len(frame)


class SimBoard:
    """Fake serial port answering like the firmware, driven by the console's simulated shot."""

    PROFILE_ID = 1396789809
    RMS_A_MV = 89.566859
    RMS_B_MV = 15.333333
    RMS_ERROR_MV = 3.0
    POWER_GUARD = 1.1
    FLOOR_W = 0.001
    TIME_GUARD = 1.1

    def __init__(self, link):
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

    def close(self):
        pass

    def write(self, data):
        with self.lock:
            for kind, seq, sid, payload in self.decoder.feed(data):
                self.command(kind, sid, payload)
        return len(data)

    def read(self, size):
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
        with self.lock:
            self.seq += 1
            self.out += encode(kind, self.seq, self.session, payload)

    def answer(self, command, ok):
        self.emit(ACK if ok else ERROR, struct.pack("<5I", command, 0 if ok else 1, self.digest(), self.state, self.faults))

    def digest(self):
        return 0x5EB1C0DE if self.configured else 0

    def command(self, kind, sid, payload):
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
            self.emit(MSG_STATUS, pack_status(self.snapshot()))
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
        elif kind == CLEAR:
            ok = self.state == 6 and not self.inputs & 0b11110
            if ok:
                self.faults = 0
                self.configured = False
                self.state = 1
            self.answer(kind, ok)
        else:
            self.answer(kind, kind == HEARTBEAT)

    def tick(self):
        now = time.monotonic()
        if now < self.next_status:
            return
        with self.lock:
            self.next_status = max(self.next_status + 0.1, now - 0.1)
            self.step(now)
            self.emit(MSG_STATUS, pack_status(self.snapshot()))
            self.emit_tr(now)

    def emit_tr(self, now):
        """Simulated MRI TR edges at the console TR period, so Start with trigger can be tested without a scanner."""
        period = max(float(self.link.scene.get("tr_s", 2) or 2), 0.05)
        while now >= self.next_tr:
            interval = 0 if self.tr_index == 0 else round(1e6 * (now - self.last_tr))
            self.emit(MSG_TR, struct.pack("<5I", self.tr_index, round(1e6 * (now - self.t0)) & 0xFFFFFFFF,
                                          interval, 0, 0))
            self.tr_index += 1
            self.last_tr = now
            self.next_tr += period

    def step(self, now):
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
        self.inputs = ((1 if armed else 0) | (4 if pulse else 0) | (8 if pulse else 0) | (16 if pulse else 0)
                       | (96 if sensitive else 0))
        self.ceiling = max(1.3 * drive_w, 1.0) if self.configured else 0.0
        self.bins.append(self.ceiling * duty * self.TIME_GUARD if firing else 0.0)
        elapsed = now - self.t0
        if self.state == 0 and elapsed >= 10.5:
            self.state = 1

    def code(self, mv):
        return max(0, min(4095, round(mv / 1000 / ADC_REF_V * ADC_CODES)))

    def rms_upper(self, mv):
        v = max(mv - self.RMS_B_MV + self.RMS_ERROR_MV, 0.0) / self.RMS_A_MV
        return max(v * v * self.POWER_GUARD, self.FLOOR_W)

    def pa_flags(self, now):
        if not self.pa_req:
            return 0
        return I_PA_REQ | (I_PA_READY if now - self.pa_on >= PA_SETTLE_S else 0)

    def snapshot(self):
        now = time.monotonic()
        elapsed = now - self.t0
        mv = [self.RMS_A_MV * math.sqrt(p) + self.RMS_B_MV + random.gauss(0, 0.6) for p in (self.forward, self.reflected)]
        span = 1.25 + 0.08 * math.sqrt(self.ceiling) if self.configured else 1.282619
        low = 1.25 - 0.08 * math.sqrt(self.ceiling) if self.configured else 0.075849
        rails = [5.03 + random.gauss(0, 0.004), 3.305 + random.gauss(0, 0.003)]
        pins = [mv[0], mv[1], span * 1000, low * 1000, span * 1000, low * 1000, rails[0] * 500, rails[1] * 500]
        return {
            "state": self.state, "faults": self.faults, "profile_id": self.PROFILE_ID, "profile_flags": 2,
            "profile_usable": 1, "time_us": self.clock_offset + int(elapsed * 1e6), "inputs": self.inputs | self.pa_flags(now),
            "ranges": 3 if self.inputs & 96 else 0, "config_digest": self.digest(),
            "rms_w": [self.rms_upper(m) for m in mv], "mean_w": [self.bins[-1], sum(self.bins) / len(self.bins)],
            "peak_w": [self.ceiling, 0.3 * self.ceiling],
            "codes": [self.code(p + random.gauss(0, 0.4)) for p in pins],
            "adc_age_us": random.randint(80, 520), "monitor_age_us": random.randint(800, 9000),
            "history_ms": min(HISTORY_MS, int(elapsed * 1000)), "configured": self.configured,
        }
