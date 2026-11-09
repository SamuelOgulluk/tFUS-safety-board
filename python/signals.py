"""Theoretical drive waveform, measured captures (demo, AD3 scope, CSV) and their analysis."""

import ctypes
import time

import numpy as np

TRAIN_POINTS = 2000
CARRIER_POINTS = 2048
TEST_TONE_HZ = 500e3
LINE_NOISE_V = 0.004
QUIET_V = 0.05
VIEWS = ("Train", "Spectrum", "Pressure", "Intensity")
WINDOWS = ("Rectangular", "Hann", "Hamming", "Blackman", "Tukey 50 %")


def shape(name, x):
    """Pulse window at x = fraction of the pulse elapsed, 0 to 1."""
    x = np.clip(np.asarray(x, dtype=float), 0, 1)
    if name == "Hann":
        return 0.5 - 0.5 * np.cos(2 * np.pi * x)
    if name == "Hamming":
        return 0.54 - 0.46 * np.cos(2 * np.pi * x)
    if name == "Blackman":
        return 0.42 - 0.5 * np.cos(2 * np.pi * x) + 0.08 * np.cos(4 * np.pi * x)
    if name == "Tukey 50 %":
        edge = np.minimum(x, 1 - x) / 0.25
        return np.where(edge < 1, 0.5 - 0.5 * np.cos(np.pi * edge), 1.0)
    return np.ones_like(x)


def _pulse(on, width, amplitude, window, start, stop):
    """Envelope of one windowed pulse starting at `on`, cut to [start, stop], with zero steps at its edges."""
    lo, hi = max(on, start), min(on + width, stop)
    if hi <= lo:
        return [], []
    x = np.linspace(0, 1, 2 if window == "Rectangular" else 129)
    t = on + width * x
    t = np.concatenate(([lo], t[(t > lo) & (t < hi)], [hi]))
    env = amplitude * shape(window, (t - on) / width)
    return [lo, *t, hi], [0.0, *env, 0.0]


def valid(protocol):
    duty = protocol["prf_hz"] * protocol["pulse_ms"] / 1000
    return protocol["f0_mhz"] > 0 and protocol["prf_hz"] > 0 and protocol["pulse_ms"] > 0 and duty <= 1


def train_window(protocol):
    """Three whole pulses with the same margin on both sides."""
    period = 1 / protocol["prf_hz"]
    return -0.08 * period, 2.08 * period + protocol["pulse_ms"] / 1000


def carrier_window(protocol):
    cycle = 1 / (protocol["f0_mhz"] * 1e6)
    return -2 * cycle, 10 * cycle


def pulse_window(protocol):
    width = protocol["pulse_ms"] / 1000
    return -0.2 * width, 1.4 * width


def theory_burst(protocol):
    """40 cycles of the ideal carrier, the record used for its spectrum."""
    f = protocol["f0_mhz"] * 1e6
    t = np.arange(2000) / (50 * f)
    return t, protocol["drive_v"] * np.sin(2 * np.pi * f * t)


def spectrum(t, v):
    """Magnitude in dB, normalised to its peak, of the part above half amplitude."""
    v = v - np.median(v)
    peak = np.abs(v).max()
    loud = np.where(np.abs(v) > 0.5 * peak)[0] if peak > 0 else []
    if len(loud) < 8:
        return None
    segment = v[loud[0]:loud[-1] + 1]
    dt = float(np.median(np.diff(t)))
    size = 8 * segment.size
    magnitude = np.abs(np.fft.rfft(segment * np.hanning(segment.size), size))
    freqs = np.fft.rfftfreq(size, dt)
    return freqs, 20 * np.log10(magnitude / magnitude.max() + 1e-9)


def plot_spec(view, protocol, result, limits, capture=None):
    """Curves, dashed reference lines and axes of one view, theoretical when capture is None."""
    threshold = result["v_threshold"]
    volts = [threshold, -threshold] if np.isfinite(threshold) else []
    scale = protocol["sensitivity_kpa_v"] * 1000
    spec = {"curves": [], "lines": [], "x": ("time", "s"), "y": ("drive", "V"), "xrange": None, "missing": ""}

    def need(data, text):
        if data is None:
            spec["missing"] = text
        return data

    if view in ("Train", "Intensity"):
        spec["xrange"] = train_window(protocol)
        if capture is None:
            t, env = theory_train(protocol)
            top, bottom = env, -env
        else:
            data = need(capture.get("train"), "no envelope in this capture")
            if data is None:
                return spec
            t, bottom, top = data
        if view == "Intensity":
            if scale <= 0:
                spec["missing"] = "needs the pressure per volt"
                return spec
            rho, c = limits["medium"]["rho_kg_m3"], limits["medium"]["c_m_s"]
            intensity = ((top - bottom) / 2 * scale) ** 2 / (2 * rho * c) / 1e4
            spec["curves"] = [(t, intensity)]
            spec["y"] = ("intensity", "W/cm²")
            period = 1 / protocol["prf_hz"]
            window = (t >= 0) & (t < 2 * period)
            if capture is None:
                spec["lines"] = [result["ispta"] / 1000]
            elif window.any():
                spec["lines"] = [float(np.mean(intensity[window]))]
            return spec
        spec["curves"] = [(t, top), (t, bottom)]
        spec["lines"] = volts
        return spec
    if view in ("Carrier", "Pressure"):
        spec["xrange"] = carrier_window(protocol)
        data = theory_carrier(protocol) if capture is None else need(capture.get("carrier"), "capture too slow for the carrier")
        if data is None:
            return spec
        t, v = data
        if view == "Pressure":
            if scale <= 0:
                spec["missing"] = "needs the pressure per volt"
                return spec
            spec["curves"] = [(t, v * scale)]
            spec["lines"] = [value * scale for value in volts]
            spec["y"] = ("pressure", "Pa")
            return spec
        spec["curves"] = [(t, v)]
        spec["lines"] = volts
        return spec
    f = protocol["f0_mhz"] * 1e6
    spec["x"] = ("frequency", "Hz")
    spec["y"] = ("magnitude", "dB")
    spec["xrange"] = (0, 4 * f)
    data = theory_burst(protocol) if capture is None else need(capture.get("carrier"), "capture too slow for the carrier")
    if data is None:
        return spec
    if capture is not None and np.ptp(data[1]) < 2 * QUIET_V:
        spec["missing"] = "no signal on the line"
        return spec
    result_db = need(spectrum(*data), "signal too weak")
    if result_db is not None:
        spec["curves"] = [result_db]
    return spec


def theory_train(protocol):
    """Envelope of the windowed pulse train over 2.5 PRF periods."""
    period = 1 / protocol["prf_hz"]
    width = protocol["pulse_ms"] / 1000
    start, stop = train_window(protocol)
    t = [start]
    env = [0.0]
    for k in range(3):
        times, values = _pulse(k * period, width, protocol["drive_v"], protocol.get("window", "Rectangular"), start, stop)
        t += times
        env += values
    t.append(stop)
    env.append(0.0)
    return np.array(t), np.array(env)


def theory_carrier(protocol):
    """Ideal sine gated on at t = 0."""
    f = protocol["f0_mhz"] * 1e6
    start, stop = carrier_window(protocol)
    t = np.linspace(start, stop, CARRIER_POINTS)
    width = protocol["pulse_ms"] / 1000
    gate = (t >= 0) & (t < width)
    return t, protocol["drive_v"] * np.sin(2 * np.pi * f * t) * gate


def _ring_envelope(t, width, tau):
    """Resonant load: exponential ring-up during the pulse, ring-down after it."""
    env = np.where((t >= 0) & (t < width), 1 - np.exp(-np.clip(t, 0, None) / tau), 0.0)
    tail = t >= width
    env[tail] = (1 - np.exp(-width / tau)) * np.exp(-(t[tail] - width) / tau)
    return env


def demo_capture(protocol, seed=0):
    """Simulated scope capture: gain error, ring-up/down, 2nd harmonic, offset and noise."""
    rng = np.random.default_rng(seed)
    f = protocol["f0_mhz"] * 1e6 * 1.002
    amplitude = protocol["drive_v"] * 0.97 * (1 + (0.006 * rng.normal() if seed else 0))
    width = protocol["pulse_ms"] / 1000
    tau = 2 / f
    fs = 50 * f
    t = (np.arange(CARRIER_POINTS) - 0.15 * CARRIER_POINTS) / fs
    env = _ring_envelope(t, width, tau)
    phase = 2 * np.pi * f * t
    v = amplitude * env * (np.sin(phase) + 0.03 * np.sin(2 * phase)) + 0.01 * amplitude
    v += rng.normal(0, 0.004 * max(amplitude, 1e-3), t.size)
    period = 1 / protocol["prf_hz"]
    start, stop = train_window(protocol)
    tt = np.linspace(start, stop, TRAIN_POINTS)
    pulse_env = np.zeros_like(tt)
    window = protocol.get("window", "Rectangular")
    for k in range(3):
        local = tt - k * period
        pulse_env = np.maximum(pulse_env, _ring_envelope(local, width, tau) * shape(window, local / width))
    tp = np.linspace(*pulse_window(protocol), TRAIN_POINTS)
    single = _ring_envelope(tp, width, tau)
    return {"source": "sim", "carrier": (t, v), "train": _demo_envelope(tt, pulse_env, amplitude, rng),
            "pulse": _demo_envelope(tp, single, amplitude, rng)}


PULSE_SPREAD = np.random.default_rng(7).normal(0, 1, 4096)


def pulse_amplitudes(protocol, index, simulated):
    """Drive of pulses `index`: as commanded, or as the simulated amplifier delivers it pulse by pulse."""
    if not simulated:
        return np.full(np.shape(index), protocol["drive_v"], dtype=float)
    return protocol["drive_v"] * 0.97 * (1 + 0.006 * PULSE_SPREAD[np.asarray(index, dtype=int) % PULSE_SPREAD.size])


def shot_timeline(protocol, until, simulated, bins=4000):
    """Peak drive in each time bin of the sonication, from 0 to `until`: bin edges and values, pulse by pulse."""
    duration = protocol["duration_s"]
    edges = np.linspace(0, duration, bins + 1)
    count = int(np.clip(np.searchsorted(edges, until, side="right") - 1, 0, bins))
    edges = edges[:count + 1]
    lo, hi = edges[:-1], edges[1:]
    prf = protocol["prf_hz"]
    width = protocol["pulse_ms"] / 1000
    index = np.floor(hi * prf)
    on = ((index / prf + width > lo) | (hi - lo >= 1 / prf)) & (index < round(prf * duration))
    return edges, np.where(on, pulse_amplitudes(protocol, index, simulated), 0.0)


def shot_window(protocol, start, stop, simulated):
    """Envelope of the pulses sent between start and stop, the pulse in progress cut at stop."""
    prf = protocol["prf_hz"]
    width = protocol["pulse_ms"] / 1000
    total = round(prf * protocol["duration_s"])
    first = max(int(np.ceil((start - width) * prf)), 0)
    last = min(int(np.floor(stop * prf)), total - 1)
    window = protocol.get("window", "Rectangular")
    t, env = [start], [0.0]
    for k in range(first, last + 1):
        times, values = _pulse(k / prf, width, float(pulse_amplitudes(protocol, k, simulated)), window, start, stop)
        t += times
        env += values
    t.append(stop)
    env.append(0.0)
    return np.array(t), np.array(env)


def simulate_line(protocol, state, seed=0):
    """Simulated scope on the amplifier output: noise when idle, the planned bursts when firing, the test tone."""
    if state == "firing":
        return demo_capture(protocol, seed)
    rng = np.random.default_rng(seed)
    level = 1.0 if state == "test" else 0.0
    fs = 50 * protocol["f0_mhz"] * 1e6
    t = (np.arange(CARRIER_POINTS) - 0.15 * CARRIER_POINTS) / fs
    phase = rng.uniform(0, 2 * np.pi)
    v = level * np.sin(2 * np.pi * TEST_TONE_HZ * t + phase) + rng.normal(0, LINE_NOISE_V, t.size)
    tt = np.linspace(*train_window(protocol), TRAIN_POINTS)
    tp = np.linspace(*pulse_window(protocol), TRAIN_POINTS)
    return {"source": "sim", "carrier": (t, v), "train": _flat(tt, level, rng), "pulse": _flat(tp, level, rng)}


def _flat(t, level, rng):
    """Min/max record of a constant amplitude with noise."""
    spread = np.abs(rng.normal(0, LINE_NOISE_V, (2, t.size))) + 2 * LINE_NOISE_V
    return t, -level - spread[1], level + spread[0]


def _demo_envelope(t, env, amplitude, rng):
    """Min/max record of a simulated envelope with offset and noise."""
    spread = np.abs(rng.normal(0, 0.003 * max(amplitude, 1e-3), (2, t.size)))
    top = amplitude * env + 0.005 * amplitude + spread[0]
    bottom = -amplitude * env + 0.005 * amplitude - spread[1]
    return t, bottom, top


def _split(line):
    for sep in (",", ";", "\t"):
        if sep in line:
            return line.split(sep)
    return line.split()


def load_csv(path, protocol, ratio):
    """Time (s) and voltage columns, e.g. a WaveForms scope export."""
    rows = []
    with open(path, encoding="utf-8", errors="ignore") as handle:
        for line in handle:
            parts = _split(line.strip())
            try:
                rows.append((float(parts[0]), float(parts[1])))
            except (ValueError, IndexError):
                continue
    if len(rows) < 10:
        raise ValueError("No time / voltage columns found in this file.")
    data = np.array(rows)
    return _from_record(data[:, 0], data[:, 1] * ratio, protocol, "csv")


def _from_record(t, v, protocol, source):
    """Carrier window around the first onset and a min/max envelope of the full record."""
    v = v - np.median(v)
    peak = np.abs(v).max()
    onset = int(np.argmax(np.abs(v) > 0.3 * peak)) if peak > 0 else 0
    t = t - t[onset]
    fs = 1 / np.median(np.diff(t))
    carrier = None
    f = protocol["f0_mhz"] * 1e6
    if fs >= 4 * f:
        spc = fs / f
        lo = max(onset - int(2 * spc), 0)
        hi = min(onset + int(20 * spc), t.size)
        carrier = (t[lo:hi], v[lo:hi])
    start, stop = pulse_window(protocol)
    inside = (t >= start) & (t <= stop)
    pulse = _minmax(t[inside], v[inside]) if inside.sum() > 10 else None
    return {"source": source, "carrier": carrier, "train": _minmax(t, v), "pulse": pulse}


def _minmax(t, v):
    bins = min(TRAIN_POINTS, t.size)
    starts = np.linspace(0, t.size, bins + 1).astype(int)[:-1]
    return t[starts], np.minimum.reduceat(v, starts), np.maximum.reduceat(v, starts)


def analyze(capture, protocol):
    """Peak amplitude, carrier frequency, pulse duration and PRF of a capture."""
    out = {"vpk": None, "f_mhz": None, "pulse_ms": None, "prf_hz": None}
    train = capture.get("train")
    if train is not None:
        t, bottom, top = train
        out["vpk"] = float(max(top.max(), -bottom.min()))
        if out["vpk"] < QUIET_V:
            return out
        env = (top - bottom) / 2
        on = env > 0.5 * env.max()
        rises = np.where(on[1:] & ~on[:-1])[0] + 1
        falls = np.where(~on[1:] & on[:-1])[0] + 1
        if rises.size and falls[falls > rises[0]].size:
            out["pulse_ms"] = float((t[falls[falls > rises[0]][0]] - t[rises[0]]) * 1000)
        if rises.size >= 2:
            out["prf_hz"] = float(1 / np.mean(np.diff(t[rises])))
    carrier = capture.get("carrier")
    if carrier is not None:
        t, v = carrier
        v = v - np.median(v)
        peak = np.abs(v).max()
        if out["vpk"] is None:
            out["vpk"] = float(peak)
        if peak >= QUIET_V:
            out["f_mhz"] = _carrier_mhz(t, v)
    return out


def _carrier_mhz(t, v):
    """Spectral peak with parabolic interpolation."""
    found = spectrum(t, v)
    if found is None:
        return None
    freqs, db = found
    k = int(np.argmax(db[1:])) + 1
    if k < db.size - 1:
        a, b, c = db[k - 1:k + 2]
        k = k + 0.5 * (a - c) / (a - 2 * b + c)
    return float(k * freqs[1] / 1e6)


class Ad3Scope:
    """Analog Discovery 3 scope through the WaveForms SDK (dwf.dll), channel 1."""

    def __init__(self):
        self.dwf = ctypes.cdll.LoadLibrary("dwf.dll")
        self.handle = None

    def error(self):
        text = ctypes.create_string_buffer(512)
        self.dwf.FDwfGetLastErrorMsg(text)
        return " ".join(text.value.decode(errors="ignore").split()) or "unknown error"

    def open(self):
        handle = ctypes.c_int()
        self.dwf.FDwfDeviceOpen(ctypes.c_int(-1), ctypes.byref(handle))
        if handle.value == 0:
            raise RuntimeError("AD3 not available (close WaveForms or stop the test tir): " + self.error())
        self.handle = handle

    def close(self):
        if self.handle is not None:
            self.dwf.FDwfDeviceClose(self.handle)
            self.handle = None

    def capture(self, protocol, ratio):
        """Carrier, pulse train and single pulse records, the device being already open."""
        handle = self.handle
        expected = max(protocol["drive_v"] / ratio, 0.05)
        f = protocol["f0_mhz"] * 1e6
        t, v = self._acquire(handle, min(50 * f, 100e6), CARRIER_POINTS, 0, expected, 0.35, 1.0)
        period = 1 / protocol["prf_hz"]
        rate = 2 * TRAIN_POINTS / (2.5 * period)
        slow = self._acquire(handle, rate, 2 * TRAIN_POINTS, 2, expected, 0.4, 2 * period + 0.5)
        width = protocol["pulse_ms"] / 1000
        rate = min(2 * TRAIN_POINTS / (1.6 * width), 100e6)
        pulse = self._acquire(handle, rate, 2 * TRAIN_POINTS, 2, expected, 0.375, period + 0.5)
        return {"source": "ad3", "carrier": (t, v * ratio), "train": self._pairs(slow, ratio),
                "pulse": self._pairs(pulse, ratio)}

    @staticmethod
    def _pairs(record, ratio):
        t, data = record
        pairs = data.reshape(-1, 2)
        return t[::2], pairs.min(axis=1) * ratio, pairs.max(axis=1) * ratio

    def _acquire(self, handle, rate, n, filter_mode, expected, pre, timeout):
        """Single triggered record; filter 0 decimates, 2 keeps min/max pairs."""
        dwf = self.dwf
        dwf.FDwfAnalogInChannelEnableSet(handle, ctypes.c_int(0), ctypes.c_int(1))
        dwf.FDwfAnalogInChannelRangeSet(handle, ctypes.c_int(0), ctypes.c_double(max(2.5 * expected, 1.0)))
        dwf.FDwfAnalogInChannelFilterSet(handle, ctypes.c_int(0), ctypes.c_int(filter_mode))
        dwf.FDwfAnalogInFrequencySet(handle, ctypes.c_double(rate))
        dwf.FDwfAnalogInBufferSizeSet(handle, ctypes.c_int(n))
        dwf.FDwfAnalogInTriggerSourceSet(handle, ctypes.c_ubyte(2))
        dwf.FDwfAnalogInTriggerAutoTimeoutSet(handle, ctypes.c_double(timeout))
        dwf.FDwfAnalogInTriggerChannelSet(handle, ctypes.c_int(0))
        dwf.FDwfAnalogInTriggerTypeSet(handle, ctypes.c_int(0))
        dwf.FDwfAnalogInTriggerLevelSet(handle, ctypes.c_double(0.3 * expected))
        dwf.FDwfAnalogInTriggerConditionSet(handle, ctypes.c_int(0))
        position = pre * n / rate
        dwf.FDwfAnalogInTriggerPositionSet(handle, ctypes.c_double(position))
        dwf.FDwfAnalogInConfigure(handle, ctypes.c_int(1), ctypes.c_int(1))
        state = ctypes.c_byte()
        deadline = time.monotonic() + timeout + n / rate + 2
        while True:
            dwf.FDwfAnalogInStatus(handle, ctypes.c_int(1), ctypes.byref(state))
            if state.value == 2:
                break
            if time.monotonic() > deadline:
                raise RuntimeError("AD3 acquisition timed out.")
            time.sleep(0.01)
        buffer = (ctypes.c_double * n)()
        dwf.FDwfAnalogInStatusData(handle, ctypes.c_int(0), buffer, ctypes.c_int(n))
        t = (np.arange(n) - n / 2) / rate + position
        return t, np.frombuffer(buffer, dtype=np.float64).copy()
