"""Calibration logic checks: py -B tests/test_calibration.py (or pytest)."""

import json
import math
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python"))
sys.dont_write_bytecode = True
import calibration as cal


def rms_points(a, b, channel=1, powers=(0.1, 1, 10, 100)):
    return [{"channel": channel, "power_w": p, "rms_mv": a * math.sqrt(p) + b} for p in powers]


def fast_points(gains):
    out = []
    for (ch, rng), g in gains.items():
        for p in (0.1, 1, 10, 100):
            out.append({"channel": ch, "range": rng, "power_w": p, "threshold_v": cal.BIAS_V + g * math.sqrt(p)})
    return out


def test_rms_fit_recovers_coefficients():
    fit = cal.fit_rms(rms_points(89.5, 15.3))
    assert fit["ok"] and abs(fit["a_mv_sqrtw"] - 89.5) < 1e-6 and abs(fit["b_mv"] - 15.3) < 1e-6
    assert abs(fit["error_mv"] - cal.LSB_MV) < 1e-6


def test_rms_fit_refuses_bad_data():
    assert not cal.fit_rms(rms_points(89.5, 15.3, powers=(1, 10, 100)))["ok"]
    assert not cal.fit_rms(rms_points(89.5, -20))["ok"]
    assert not cal.fit_rms([{"power_w": p, "rms_mv": 0} for p in (1, 2, 3, 4)])["ok"]


def test_fast_fit_bounds_and_groups():
    gains = {(1, 0): 0.08, (1, 1): 0.24, (2, 0): 0.08, (2, 1): 0.8}
    fits = cal.fit_fast(fast_points(gains))
    for key, g in gains.items():
        fit = fits[key]
        assert fit["ok"] and fit["lower_v_sqrtw"] < g < fit["upper_v_sqrtw"]
    missing = cal.fit_fast(fast_points({(1, 0): 0.08}))
    assert not missing[(2, 1)]["ok"]
    decreasing = fast_points({(1, 0): 0.08})
    decreasing[-1]["threshold_v"] = cal.BIAS_V + 0.001
    assert not cal.fit_fast(decreasing)[(1, 0)]["ok"]


def test_evaluators():
    ok, _, _ = cal.ev_noise({"j1_rms_mv": 5, "j1_pk_mv": 30, "j2_rms_mv": 6, "j2_pk_mv": 49}, [])
    assert ok
    ok, _, _ = cal.ev_noise({"j1_rms_mv": 5, "j1_pk_mv": 30, "j2_rms_mv": 6, "j2_pk_mv": 50}, [])
    assert not ok
    ok, _, _ = cal.ev_orientation({"base_ch0_mv": 15, "base_ch1_mv": 15, "sig_ch0_mv": 200, "sig_ch1_mv": 20}, [])
    assert ok
    ok, _, _ = cal.ev_orientation({"base_ch0_mv": 15, "base_ch1_mv": 15, "sig_ch0_mv": 200, "sig_ch1_mv": 150}, [])
    assert not ok
    ok, _, r = cal.ev_rails({"v5_gui": 5.05, "v5_dmm": 5.0, "v33_gui": 3.3, "v33_dmm": 3.3}, [])
    assert ok and abs(r["v5"]["gain"] - 5.0 / 5.05) < 1e-9
    ok, _, _ = cal.ev_rails({"v5_gui": 5.2, "v5_dmm": 5.0, "v33_gui": 3.3, "v33_dmm": 3.3}, [])
    assert not ok
    ok, _, _ = cal.ev_pulse({"measured_uj": 105, "reference_uj": 100}, [])
    assert ok
    ok, _, _ = cal.ev_cutoff({"gap_ns": 600, "vds_v": 300, "rf_off_us": 0.8}, [])
    assert ok
    ok, _, _ = cal.ev_cutoff({"gap_ns": 600, "vds_v": 500, "rf_off_us": 0.8}, [])
    assert not ok


def test_store_roundtrip_and_calibrated_power():
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "cal.json"
        store = cal.Store(path)
        assert not store.load() and store.counts() == (0, len(cal.STEPS))
        points = rms_points(89.5, 15.3) + rms_points(60.0, 10.0, channel=2)
        ok, lines, result = cal.ev_rms({}, points)
        assert ok
        store.save_step("rms", {}, points, ok, lines, result, 123, "meter A")
        again = cal.Store(path)
        assert again.load() and again.status("rms") == "pass" and again.counts()[0] == 1
        power = again.calibrated_power(1, 89.5 * 2 + 15.3)
        assert abs(power - 4.0) < 1e-6
        assert again.calibrated_power(1, 0.0) == 0.0
        assert again.record("rms")["firmware_profile_id"] == 123 and again.record("rms")["note"] == "meter A"
        again.clear_step("rms")
        assert again.status("rms") == "todo" and cal.Store(path).load()
        assert len(json.loads(path.read_text())["history"]) == 2


def test_corrupt_file_is_kept_until_saved():
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "cal.json"
        path.write_text("{ not json", encoding="utf-8")
        store = cal.Store(path)
        assert not store.load() and store.error
        assert path.read_text() == "{ not json"


def test_export_profile_needs_both_fits():
    with tempfile.TemporaryDirectory() as folder:
        store = cal.Store(Path(folder) / "cal.json")
        out = Path(folder) / "profile.json"
        try:
            store.export_profile(out=out)
            raise AssertionError("export without fits must fail")
        except ValueError:
            pass
        base = cal.BASE_PROFILE
        if not base.exists():
            return
        ok, lines, result = cal.ev_rms({}, rms_points(89.5, 15.3) + rms_points(60.0, 10.0, channel=2))
        store.save_step("rms", {}, [], ok, lines, result)
        gains = {(1, 0): 0.08, (1, 1): 0.24, (2, 0): 0.08, (2, 1): 0.8}
        fpoints = fast_points(gains)
        ok, lines, result = cal.ev_fast({}, fpoints)
        store.save_step("fast", {}, fpoints, ok, lines, result)
        store.export_profile(out=out)
        profile = json.loads(out.read_text())
        assert profile["qualified"] is False and abs(profile["rms_a_mv_sqrtw"][1] - 60.0) < 1e-6
        assert profile["fast_min_v_sqrtw"][1][1] < 0.8


def test_live_values():
    status = {"codes": [100, 200, 1706, 1000, 1706, 1000, 3425, 2253]}
    live = cal.live_values(status)
    assert abs(live["v5"] - 3425 * 3 / 4096 * 2) < 1e-9 and abs(live["thr1_v"] - 1706 * 3 / 4096) < 1e-9


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
