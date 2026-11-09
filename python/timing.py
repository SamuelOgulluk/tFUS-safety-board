"""Pulse timing: PRF, Ton, Toff and duty cycle are linked, any two of them set the other two."""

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
