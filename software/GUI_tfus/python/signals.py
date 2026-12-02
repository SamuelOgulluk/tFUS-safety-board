"""Theoretical drive waveform: Tukey-windowed RF pulse train envelope.

Structure of this file:
1. `PulseEnvelope` — evaluates the Tukey window, samples three consecutive
   pulses, and formats the plot specification (+/- curves and FDA ceiling lines).
2. Module-level compatibility aliases.
"""

import numpy as np


# =============================================================================
# 1. Pulse envelope generator
# =============================================================================

class PulseEnvelope:
    """Generates the planned Tukey-windowed voltage envelope for display on the console plots."""

    @staticmethod
    def tukey_window(alpha, x):
        """Evaluate a Tukey window at normalized pulse positions `x` in [0, 1] (0 = rect, 1 = Hann)."""
        x = np.clip(np.asarray(x, dtype=float), 0, 1)
        if alpha <= 0:
            return np.ones_like(x)
        edge = np.minimum(x, 1 - x) / (min(alpha, 1) / 2)
        return np.where(edge < 1, 0.5 - 0.5 * np.cos(np.pi * edge), 1.0)

    @staticmethod
    def is_valid(protocol):
        """Return True when frequency, PRF, pulse width, and duty cycle define a drawable train."""
        duty = protocol["prf_hz"] * protocol["pulse_ms"] / 1000
        return protocol["f0_mhz"] > 0 and protocol["prf_hz"] > 0 and protocol["pulse_ms"] > 0 and duty <= 1

    @staticmethod
    def window(protocol):
        """Return the time span (seconds) covering three whole pulses with symmetric margins."""
        period = 1 / protocol["prf_hz"]
        return -0.08 * period, 2.08 * period + protocol["pulse_ms"] / 1000

    @classmethod
    def sample_train(cls, protocol):
        """Sample the upper envelope `(times_s, voltage_v)` of three consecutive windowed pulses."""
        period = 1 / protocol["prf_hz"]
        width = protocol["pulse_ms"] / 1000
        start, stop = cls.window(protocol)
        times, values = [start], [0.0]
        for index in range(3):
            pulse_t, pulse_v = cls._single_pulse(
                index * period,
                width,
                protocol["drive_v"],
                protocol.get("tukey", 0.0),
                start,
                stop,
            )
            times += pulse_t
            values += pulse_v
        times.append(stop)
        values.append(0.0)
        return np.array(times), np.array(values)

    @classmethod
    def plot_spec(cls, protocol, safety_result):
        """Return symmetric +/- envelope curves, +/- FDA voltage threshold lines, and x-axis span."""
        threshold = safety_result["v_threshold"]
        t, env = cls.sample_train(protocol)
        return {
            "curves": [(t, env), (t, -env)],
            "lines": [threshold, -threshold] if np.isfinite(threshold) else [],
            "xrange": cls.window(protocol),
        }

    # -------------------------------------------------------------------------
    # Auxiliary pulse sampling helper
    # -------------------------------------------------------------------------

    @classmethod
    def _single_pulse(cls, start_s, width_s, amplitude_v, alpha, view_start_s, view_stop_s):
        """Sample one windowed pulse clipped to `[view_start_s, view_stop_s]` with zero steps at edges."""
        lo, hi = max(start_s, view_start_s), min(start_s + width_s, view_stop_s)
        if hi <= lo:
            return [], []
        x = np.linspace(0, 1, 2 if alpha <= 0 else 129)
        t = start_s + width_s * x
        t = np.concatenate(([lo], t[(t > lo) & (t < hi)], [hi]))
        env = amplitude_v * cls.tukey_window(alpha, (t - start_s) / width_s)
        return [lo, *t, hi], [0.0, *env, 0.0]


# =============================================================================
# 2. Module-level compatibility aliases
# =============================================================================

shape = PulseEnvelope.tukey_window
valid = PulseEnvelope.is_valid
train_window = PulseEnvelope.window
theory_train = PulseEnvelope.sample_train
train_spec = PulseEnvelope.plot_spec
