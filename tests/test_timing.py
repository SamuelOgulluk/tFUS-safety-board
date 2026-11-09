"""Linked pulse timing checks: py -B tests/test_timing.py"""

import itertools
import math
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python"))
sys.dont_write_bytecode = True
import timing


def close(a, b):
    return all(math.isclose(a[key], b[key], rel_tol=1e-9, abs_tol=1e-9) for key in timing.KEYS)


def test_solve_any_pair():
    rng = random.Random(3)
    for _ in range(500):
        on = rng.uniform(0.01, 100)
        off = rng.uniform(0.01, 1000)
        truth = {"prf_hz": 1000 / (on + off), "on_ms": on, "off_ms": off, "duty_pct": 100 * on / (on + off)}
        for a, b in itertools.combinations(timing.KEYS, 2):
            assert close(timing.solve((a, truth[a]), (b, truth[b])), truth), (a, b)


def test_solve_rejects():
    assert timing.solve(("prf_hz", 10), ("on_ms", 200)) is None
    assert timing.solve(("prf_hz", 0), ("on_ms", 1)) is None
    assert timing.solve(("on_ms", 0), ("off_ms", 5)) is None
    assert timing.solve(("off_ms", 5), ("duty_pct", 100)) is None
    assert timing.solve(("prf_hz", 10), ("prf_hz", 20)) is None
    assert timing.solve(("on_ms", 10), ("duty_pct", 100))["off_ms"] == 0


def test_update_keeps_last_edited():
    now = {"prf_hz": 10, "on_ms": 10, "off_ms": 90, "duty_pct": 10}
    result, fixed = timing.update(now, "off_ms", 40, ["on_ms", "prf_hz"])
    assert fixed == "on_ms" and close(result, {"prf_hz": 20, "on_ms": 10, "off_ms": 40, "duty_pct": 20})
    result, fixed = timing.update(now, "off_ms", 40, ["duty_pct", "on_ms"])
    assert fixed == "duty_pct" and math.isclose(result["on_ms"], 40 / 9)
    result, fixed = timing.update(now, "prf_hz", 5, ["on_ms"])
    assert fixed == "on_ms" and math.isclose(result["off_ms"], 190)


def test_update_falls_back():
    now = {"prf_hz": 10, "on_ms": 10, "off_ms": 90, "duty_pct": 10}
    result, fixed = timing.update(now, "prf_hz", 200, ["on_ms", "duty_pct"])
    assert fixed == "duty_pct" and math.isclose(result["on_ms"], 0.5)
    assert timing.update(now, "prf_hz", 0, ["on_ms"]) == (None, None)


def test_session():
    now = {"on_s": 40, "off_s": 20, "blocks": 3, "total_s": 160}
    assert timing.session_solve(now, "total_s")["total_s"] == 160
    assert timing.session_solve({**now, "total_s": 100}, "on_s")["on_s"] == 20
    assert timing.session_solve({**now, "total_s": 200}, "off_s")["off_s"] == 40
    assert timing.session_solve({**now, "blocks": 1}, "off_s") is None
    assert timing.session_solve({**now, "total_s": 30}, "off_s") is None
    assert timing.session_solve({**now, "blocks": 2.5}, "total_s") is None


def test_session_update():
    now = {"on_s": 40, "off_s": 20, "blocks": 4, "total_s": 160}
    result, derived = timing.session_update(now, "blocks", ["off_s", "on_s", "total_s"])
    assert derived == "total_s" and result["total_s"] == 220
    result, derived = timing.session_update({**now, "total_s": 100}, "total_s", ["total_s", "on_s", "off_s"])
    assert derived == "on_s" and result["on_s"] == 10
    result, derived = timing.session_update({**now, "total_s": 10}, "total_s", ["total_s", "on_s", "off_s"])
    assert result is None and derived is None


if __name__ == "__main__":
    for test in (test_solve_any_pair, test_solve_rejects, test_update_keeps_last_edited, test_update_falls_back,
                 test_session, test_session_update):
        test()
        print("ok", test.__name__)
