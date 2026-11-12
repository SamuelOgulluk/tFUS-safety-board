"""Theoretical drive waveform: Tukey-windowed pulse train envelope."""

import numpy as np

def shape(alpha, x):
    """Tukey window at x = fraction of the pulse elapsed: alpha is the tapered fraction, 0 rectangular, 1 Hann."""
    x = np.clip(np.asarray(x, dtype=float), 0, 1)
    if alpha <= 0:
        return np.ones_like(x)
    edge = np.minimum(x, 1 - x) / (min(alpha, 1) / 2)
    return np.where(edge < 1, 0.5 - 0.5 * np.cos(np.pi * edge), 1.0)


def _pulse(on, width, amplitude, alpha, start, stop):
    """Envelope of one windowed pulse starting at `on`, cut to [start, stop], with zero steps at its edges."""
    lo, hi = max(on, start), min(on + width, stop)
    if hi <= lo:
        return [], []
    x = np.linspace(0, 1, 2 if alpha <= 0 else 129)
    t = on + width * x
    t = np.concatenate(([lo], t[(t > lo) & (t < hi)], [hi]))
    env = amplitude * shape(alpha, (t - on) / width)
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
    """Envelope of the Tukey-windowed pulse train over 2.5 PRF periods."""
    period = 1 / protocol["prf_hz"]
    width = protocol["pulse_ms"] / 1000
    start, stop = train_window(protocol)
    t = [start]
    env = [0.0]
    for k in range(3):
        times, values = _pulse(k * period, width, protocol["drive_v"], protocol.get("tukey", 0.0), start, stop)
        t += times
        env += values
    t.append(stop)
    env.append(0.0)
    return np.array(t), np.array(env)
