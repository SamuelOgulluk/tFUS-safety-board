"""Theoretical drive waveform: windowed pulse train envelope."""

import numpy as np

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


def train_spec(protocol, result):
    """Envelope curves, ± circuit threshold and time range of the planned pulse train."""
    threshold = result["v_threshold"]
    t, env = theory_train(protocol)
    return {"curves": [(t, env), (t, -env)], "lines": [threshold, -threshold] if np.isfinite(threshold) else [],
            "xrange": train_window(protocol)}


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
