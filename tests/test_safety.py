"""Independent check of the FDA limit computation: py tests/test_safety.py [--matlab]"""

import json
import math
import random
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python"))
import safety

LIMITS = safety.load_limits()
RHO = LIMITS["medium"]["rho_kg_m3"]
C = LIMITS["medium"]["c_m_s"]


def protocol(**changes):
    base = {"f0_mhz": 0.5, "sensitivity_kpa_v": 150, "drive_v": 2.5, "prf_hz": 10, "pulse_ms": 10,
            "duration_s": 40, "margin_pct": 12}
    return {**base, **changes}


def reference(p):
    """Same metrics recomputed in SI units, without sharing any code with safety.py."""
    pa = p["sensitivity_kpa_v"] * 1e3 * p["drive_v"]
    intensity = pa ** 2 / (2 * RHO * C)
    duty = p["prf_hz"] * p["pulse_ms"] * 1e-3
    return {"mi": pa / 1e6 / math.sqrt(p["f0_mhz"]), "isppa": intensity / 1e4, "ispta": intensity * duty / 10}


def close(a, b, rel=1e-12):
    return math.isclose(a, b, rel_tol=rel, abs_tol=1e-15)


def random_protocol(rng):
    prf = 10 ** rng.uniform(-1, 4)
    return protocol(f0_mhz=rng.uniform(0.1, 5), sensitivity_kpa_v=10 ** rng.uniform(0, 3),
                    drive_v=10 ** rng.uniform(-2, 2.5), prf_hz=prf, pulse_ms=rng.uniform(0.001, 1) * 1000 / prf,
                    duration_s=rng.uniform(1, 600), margin_pct=rng.uniform(0, 50))


def test_file():
    lim = LIMITS["limits"]
    assert (lim["mi"]["max"], lim["isppa"]["max"], lim["ispta"]["max"]) == (1.9, 190, 720)
    assert (lim["isppa"]["unit"], lim["ispta"]["unit"]) == ("W/cm2", "mW/cm2")


def test_hand_values():
    r = safety.evaluate(protocol(sensitivity_kpa_v=1000, drive_v=1, prf_hz=100, pulse_ms=1), LIMITS)
    assert close(r["pressure_mpa"], 1.0)
    assert abs(r["isppa"] - 33.8058) < 1e-3
    assert abs(r["ispta"] - 3380.58) < 1e-1
    assert abs(r["mi"] - 1.41421) < 1e-4
    r = safety.evaluate(protocol(), LIMITS)
    assert abs(r["pmax_mpa"]["ispta"] - 0.461500) < 1e-5
    assert abs(r["pmax_mpa"]["isppa"] - 2.370730) < 1e-5
    assert abs(r["pmax_mpa"]["mi"] - 1.343503) < 1e-5
    assert r["binding"] == "ispta" and abs(r["v_limit"] - 3.07666) < 1e-4
    assert r["v_threshold"] == 2.70


def test_random():
    rng = random.Random(1)
    for _ in range(20000):
        p = random_protocol(rng)
        r = safety.evaluate(p, LIMITS)
        ref = reference(p)
        assert not r["errors"], (p, r["errors"])
        for key in safety.KEYS:
            assert close(r[key], ref[key], 1e-10), (key, p)
            assert close(r["ratio"][key], ref[key] / LIMITS["limits"][key]["max"], 1e-10)
            at = reference(dict(p, drive_v=r["vmax"][key]))[key]
            assert close(at, LIMITS["limits"][key]["max"], 1e-10), (key, p)
        assert r["v_limit"] == min(r["vmax"].values())
        exact = r["v_limit"] * (1 - p["margin_pct"] / 100)
        assert exact - 0.01 - 1e-9 < r["v_threshold"] <= exact + 1e-9
        top = safety.evaluate(dict(p, drive_v=r["v_threshold"]), LIMITS)
        assert top["ok"] and all(top["ratio"][key] <= 1 for key in safety.KEYS), p
        over = safety.evaluate(dict(p, drive_v=r["v_limit"] * 1.0001), LIMITS)
        assert not over["ok"] and over["ratio"][over["binding"]] > 1, p
        assert not safety.evaluate(dict(p, drive_v=r["v_threshold"] + 0.01), LIMITS)["ok"], p
        assert r["ok"] == (p["drive_v"] <= r["v_threshold"])


def test_derating():
    p = protocol(f0_mhz=0.65, sensitivity_kpa_v=100, drive_v=3)
    water = safety.evaluate(p, LIMITS)
    r = safety.evaluate(dict(p, depth_cm=3), LIMITS)
    factor = 10 ** (-0.3 * 0.65 * 3 / 20)
    assert close(r["derating"], factor) and close(r["pressure_mpa"], water["pressure_mpa"])
    assert close(r["derated_mpa"], 0.3 * factor)
    for key in safety.KEYS:
        assert close(r[key], water[key] * (factor if key == "mi" else factor ** 2), 1e-10), key
        assert close(r["vmax"][key], water["vmax"][key] / factor, 1e-10), key
    top = safety.evaluate(dict(p, depth_cm=3, drive_v=r["v_limit"]), LIMITS)
    assert close(top["ratio"][top["binding"]], 1, 1e-10)
    assert safety.evaluate(dict(p, depth_cm=-1), LIMITS)["errors"]


def test_errors():
    bad = [dict(f0_mhz=0), dict(sensitivity_kpa_v=0), dict(prf_hz=0), dict(pulse_ms=0), dict(pulse_ms=200),
           dict(duration_s=0), dict(margin_pct=100), dict(margin_pct=-1)]
    for change in bad:
        r = safety.evaluate(protocol(**change), LIMITS)
        assert r["errors"] and not r["ok"], change
    assert safety.evaluate(protocol(pulse_ms=100), LIMITS)["ok"] is False
    assert not safety.evaluate(protocol(pulse_ms=100, drive_v=0.5), LIMITS)["errors"]


def test_transducers():
    found = safety.load_transducers()
    assert found and all(item["f0_mhz"] > 0 for item in found)
    assert len({item["name"] for item in found}) == len(found)
    folder = Path(tempfile.mkdtemp())
    good = {"transducers": [{"name": "A", "f0_mhz": 0.5, "kpa_per_v": 60, "focal_mm": None, "aperture_mm": 0}]}
    (folder / "good.json").write_text(json.dumps(good))
    item = safety.load_transducers(folder / "good.json")[0]
    assert item == {"name": "A", "f0_mhz": 0.5, "kpa_per_v": 60.0, "focal_mm": None, "aperture_mm": None,
                    "measured": False, "source": ""}
    for bad in ({"transducers": []}, {"transducers": [{"name": "", "f0_mhz": 1}]},
                {"transducers": [{"name": "D", "f0_mhz": 1, "kpa_per_v_measured": "yes"}]},
                {"transducers": [{"name": "B", "f0_mhz": None}]}, {"transducers": [{"name": "C", "f0_mhz": "1"}]}):
        (folder / "bad.json").write_text(json.dumps(bad))
        try:
            safety.load_transducers(folder / "bad.json")
        except ValueError:
            continue
        raise AssertionError(bad)


def test_matlab():
    rng = random.Random(2)
    cases = [random_protocol(rng) for _ in range(200)] + [protocol()]
    cases = [dict(p, depth_cm=rng.choice((0, rng.uniform(0, 10)))) for p in cases]
    folder = Path(tempfile.mkdtemp())
    (folder / "cases.json").write_text(json.dumps(cases))
    script = (f"addpath('{ROOT / 'matlab'}'); lim = jsondecode(fileread('{safety.LIMITS_FILE}'));"
              f"cases = jsondecode(fileread('{folder / 'cases.json'}')); out = cell(numel(cases), 1);"
              "for i = 1:numel(cases), r = safety_eval(cases(i), lim);"
              "out{i} = struct('v', [r.mi r.isppa r.ispta r.v_limit r.v_threshold], 'b', r.binding, 'ok', r.ok); end;"
              f"fid = fopen('{folder / 'out.json'}', 'w'); fwrite(fid, jsonencode(out)); fclose(fid);")
    subprocess.run(["matlab", "-batch", script], check=True)
    results = json.loads((folder / "out.json").read_text())
    for p, m in zip(cases, results):
        r = safety.evaluate(p, LIMITS)
        mine = [r["mi"], r["isppa"], r["ispta"], r["v_limit"], r["v_threshold"]]
        assert all(close(a, b, 1e-12) for a, b in zip(mine, m["v"])), (p, mine, m["v"])
        assert m["b"] == r["binding"] and m["ok"] == r["ok"], p
    print(f"matlab: {len(cases)} protocols identical")


if __name__ == "__main__":
    tests = [test_file, test_hand_values, test_random, test_derating, test_errors, test_transducers] + ([test_matlab] if "--matlab" in sys.argv else [])
    for test in tests:
        test()
        print("ok", test.__name__)
