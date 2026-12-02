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
    s = timing.session(2, 15, 10, 4)
    assert (s["on_s"], s["off_s"], s["total_s"]) == (30, 20, 200)


def test_session_update():
    now = {"tr_s": 2, "on_tr": 15, "off_tr": 15, "blocks": 5, "acq_min": 5}
    result, derived = timing.session_update({**now, "blocks": 10}, "blocks", "blocks")
    assert derived == "acq_min" and result["acq_min"] == 10
    result, derived = timing.session_update({**now, "acq_min": 7.4}, "acq_min", "acq_min")
    assert derived == "blocks" and result["blocks"] == 7 and result["acq_min"] == 7
    result, derived = timing.session_update({**now, "tr_s": 1}, "tr_s", "blocks")
    assert derived == "blocks" and result["blocks"] == 10 and result["acq_min"] == 5
    result, derived = timing.session_update({**now, "tr_s": 1}, "tr_s", "acq_min")
    assert result["blocks"] == 5 and result["acq_min"] == 2.5
    assert timing.session_update({**now, "acq_min": 0}, "acq_min", "acq_min")[0]["blocks"] == 1
    assert timing.session_update({**now, "tr_s": 0}, "tr_s", "acq_min") == (None, None)
    assert timing.session_update({**now, "on_tr": 0}, "on_tr", "acq_min") == (None, None)


if __name__ == "__main__":
    for test in (test_solve_any_pair, test_solve_rejects, test_update_keeps_last_edited, test_update_falls_back,
                 test_session, test_session_update):
        test()
        print("ok", test.__name__)
