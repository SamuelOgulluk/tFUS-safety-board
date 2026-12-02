"""Linked timing calculations for pulse trains and block-design fMRI sessions.

Structure of this file:
1. `PulseTiming` — solves and updates the 4 linked single-pulse quantities
   (PRF, T_RF, T_gap, duty cycle).
2. `SessionSchedule` — computes ON/OFF block durations and keeps block count
   and total acquisition time synchronized.
3. Module-level compatibility aliases (`solve`, `update`, `session`, `session_update`).
"""

import math

KEYS = ("prf_hz", "on_ms", "off_ms", "duty_pct")
SESSION_KEYS = ("tr_s", "on_tr", "off_tr", "blocks", "acq_min")


# =============================================================================
# 1. Single-pulse linked timing
# =============================================================================

class PulseTiming:
    """Solves the 4 linked pulse parameters (PRF, T_RF, T_gap, duty cycle) from any consistent pair."""

    KEYS = KEYS

    @classmethod
    def solve(cls, first, second):
        """Return all 4 pulse fields from two `(key, value)` pairs, or None if inconsistent."""
        known = dict([first, second])
        if not cls._valid_pair(known):
            return None
        try:
            period, on = cls._period_and_on_ms(known)
        except ZeroDivisionError:
            return None
        if not (math.isfinite(period) and period > 0 and 0 < on <= period * (1 + 1e-12)):
            return None
        on = min(on, period)
        return {
            "prf_hz": 1000 / period,
            "on_ms": on,
            "off_ms": period - on,
            "duty_pct": 100 * on / period,
        }

    @classmethod
    def update(cls, current, edited, value, order):
        """Recompute linked timing after editing one field, keeping the most recently edited peer fixed."""
        others = [key for key in order if key != edited] + [
            key for key in cls.KEYS if key != edited and key not in order
        ]
        for fixed in others:
            result = cls.solve((edited, value), (fixed, current[fixed]))
            if result is not None:
                return result, fixed
        return None, None

    # -------------------------------------------------------------------------
    # Auxiliary helpers
    # -------------------------------------------------------------------------

    @staticmethod
    def _valid_pair(known):
        """Verify that two distinct finite non-negative pulse parameters were provided."""
        return len(known) == 2 and all(math.isfinite(v) and v >= 0 for v in known.values())

    @staticmethod
    def _period_and_on_ms(known):
        """Derive `(period_ms, on_ms)` from any two of PRF, T_RF, T_gap, and duty cycle."""
        if "prf_hz" in known:
            period = 1000 / known["prf_hz"]
            if "on_ms" in known:
                return period, known["on_ms"]
            if "off_ms" in known:
                return period, period - known["off_ms"]
            return period, period * known["duty_pct"] / 100
        if "on_ms" in known:
            on = known["on_ms"]
            period = on + known["off_ms"] if "off_ms" in known else on * 100 / known["duty_pct"]
            return period, on
        duty = known["duty_pct"] / 100
        period = known["off_ms"] / (1 - duty)
        return period, period - known["off_ms"]


# =============================================================================
# 2. Block-design session schedule
# =============================================================================

class SessionSchedule:
    """Computes ON/OFF block durations and keeps block count and total acquisition time synchronized."""

    KEYS = SESSION_KEYS

    @staticmethod
    def durations(tr_s, on_tr, off_tr, blocks):
        """Return durations in seconds of one ON block, one OFF rest, and the full acquisition."""
        return {
            "on_s": tr_s * on_tr,
            "off_s": tr_s * off_tr,
            "total_s": blocks * tr_s * (on_tr + off_tr),
        }

    @classmethod
    def update(cls, current, edited, derived):
        """Recompute session parameters after one edit; returns `(None, None)` if impossible."""
        tr, on, off, count, acq = (current[key] for key in cls.KEYS)
        block = tr * (round(on) + round(off))
        if not (tr > 0 and round(on) >= 1 and round(off) >= 0 and block > 0):
            return None, None
        if edited in ("blocks", "acq_min"):
            derived = "acq_min" if edited == "blocks" else "blocks"
        if derived == "blocks":
            count = max(1, round(acq * 60 / block))
        count = round(count)
        if count < 1:
            return None, None
        return {
            "tr_s": tr,
            "on_tr": round(on),
            "off_tr": round(off),
            "blocks": count,
            "acq_min": count * block / 60,
        }, derived


# =============================================================================
# 3. Module-level compatibility aliases
# =============================================================================

solve = PulseTiming.solve
update = PulseTiming.update
session = SessionSchedule.durations
session_update = SessionSchedule.update
