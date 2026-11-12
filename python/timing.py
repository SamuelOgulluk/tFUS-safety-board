"""Linked timing: PRF, T_RF, T_gap and duty cycle of the pulse; TR, TR on, TR off, blocks and acquisition of the session."""

import math

KEYS = ("prf_hz", "on_ms", "off_ms", "duty_pct")


def solve(first, second):
    """Full timing from two (key, value) pairs, or None if they are inconsistent."""
    known = dict([first, second])
    if len(known) != 2 or not all(math.isfinite(v) and v >= 0 for v in known.values()):
        return None
    try:
        if "prf_hz" in known:
            period = 1000 / known["prf_hz"]
            if "on_ms" in known:
                on = known["on_ms"]
            elif "off_ms" in known:
                on = period - known["off_ms"]
            else:
                on = period * known["duty_pct"] / 100
        elif "on_ms" in known:
            on = known["on_ms"]
            period = on + known["off_ms"] if "off_ms" in known else on * 100 / known["duty_pct"]
        else:
            duty = known["duty_pct"] / 100
            period = known["off_ms"] / (1 - duty)
            on = period - known["off_ms"]
    except ZeroDivisionError:
        return None
    if not (math.isfinite(period) and period > 0 and 0 < on <= period * (1 + 1e-12)):
        return None
    on = min(on, period)
    return {"prf_hz": 1000 / period, "on_ms": on, "off_ms": period - on, "duty_pct": 100 * on / period}


def update(current, edited, value, order):
    """Timing after editing one value: the most recently edited other value stays fixed when it can."""
    others = [key for key in order if key != edited] + [key for key in KEYS if key != edited and key not in order]
    for fixed in others:
        result = solve((edited, value), (fixed, current[fixed]))
        if result is not None:
            return result, fixed
    return None, None


SESSION_KEYS = ("tr_s", "on_tr", "off_tr", "blocks", "acq_min")


def session(tr, on, off, blocks):
    """Seconds of one ON part, one OFF part and the acquisition: blocks x (ON + OFF), the last OFF included."""
    return {"on_s": tr * on, "off_s": tr * off, "total_s": blocks * tr * (on + off)}


def session_update(current, edited, derived):
    """Session after one edit: blocks or acquisition, whichever was not set last, follows; (None, None) if impossible."""
    tr, on, off, n, acq = (current[key] for key in SESSION_KEYS)
    block = tr * (round(on) + round(off))
    if not (tr > 0 and round(on) >= 1 and round(off) >= 0 and block > 0):
        return None, None
    if edited in ("blocks", "acq_min"):
        derived = "acq_min" if edited == "blocks" else "blocks"
    if derived == "blocks":
        n = max(1, round(acq * 60 / block))
    n = round(n)
    if n < 1:
        return None, None
    return {"tr_s": tr, "on_tr": round(on), "off_tr": round(off), "blocks": n, "acq_min": n * block / 60}, derived
