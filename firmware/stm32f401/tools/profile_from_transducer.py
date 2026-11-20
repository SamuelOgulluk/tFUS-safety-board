"""Derive a firmware calibration profile from a transducer of GUI_tfus/safety/transducers.json.

The transducer sets only: frequency, the two acoustic coefficients (pressure_squared_mpa2_per_w and intensity_wcm2_per_w)
and the regulatory limits (from fda_limits.json). Every other coefficient (board, detectors, DAC) is copied unchanged from a
base profile, so it keeps whatever status that base has. The result is ALWAYS written as qualified=false: a derived value is
not a measurement, and this script never sets a qualification flag.

Conversion (peak drive V, input resistance R, peak pressure p = k*V):
    p^2 [MPa^2] = (k/1000)^2 * V^2 = (k/1000)^2 * 2*R*P      ->  pressure_squared_mpa2_per_w = (k/1000)^2 * 2*R
    Isppa = p^2/(2*rho*c)                                      ->  intensity_wcm2_per_w = pressure_squared_mpa2_per_w*1e12/(2*rho*c)/1e4
R is the real input resistance seen by the amplifier, matching network included. It is NOT in transducers.json: pass --z-in-ohm
(default 50, which is only a placeholder until the impedance is measured).

Usage:
    python tools/profile_from_transducer.py "BrainSonix 30 mm" [--z-in-ohm 50] [--base profiles/bench_example.json] [--out profiles/]
"""
import argparse
import json
import re
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
FW = HERE.parent
GUI = FW.parent.parent.parent / "GUI_tfus" / "safety"


def slug(name):
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def derive(name, z_in, base_path, transducers_path=GUI / "transducers.json", limits_path=GUI / "fda_limits.json"):
    tr = json.loads(Path(transducers_path).read_text(encoding="utf-8"))["transducers"]
    lim = json.loads(Path(limits_path).read_text(encoding="utf-8"))
    entry = next((t for t in tr if t["name"] == name), None)
    if entry is None:
        raise SystemExit("Unknown transducer %r. Available: %s" % (name, ", ".join(t["name"] for t in tr)))
    k, f0 = entry.get("kpa_per_v"), entry.get("f0_mhz")
    if not k or k <= 0 or not f0 or f0 <= 0 or z_in <= 0:
        raise SystemExit("kpa_per_v, f0_mhz and --z-in-ohm must be positive numbers")
    rho, c = lim["medium"]["rho_kg_m3"], lim["medium"]["c_m_s"]
    p2 = (k / 1000.0) ** 2 * 2.0 * z_in
    inten = p2 * 1e12 / (2.0 * rho * c) / 1e4
    base = json.loads(Path(base_path).read_text(encoding="utf-8-sig"))
    prof = dict(base)
    ident = zlib.crc32(("%s|%s|%s" % (name, k, z_in)).encode()) or 1
    measured = bool(entry.get("kpa_per_v_measured"))
    prof.update({
        "id": ident,
        "qualified": False,
        "calibration_id": "DERIVED-UNQUALIFIED-" + slug(name).upper(),
        "frequency_hz": int(round(f0 * 1e6)),
        "pressure_squared_mpa2_per_w": round(p2, 6),
        "intensity_wcm2_per_w": round(inten, 6),
        "mi_limit": lim["limits"]["mi"]["max"],
        "isppa_limit": lim["limits"]["isppa"]["max"],
        "ispta_limit": lim["limits"]["ispta"]["max"] / 1000.0,
    })
    prof["qualification"] = {key: False for key in base.get("qualification", {})}
    prof["notes"] = (
        "Derived from GUI_tfus/safety/transducers.json for '%s': k=%s kPa/V (%s), f0=%s MHz, assumed input resistance %s ohm "
        "(not measured). Acoustic coefficients computed in free-field water. All board/detector coefficients are copied from %s and "
        "keep its status. Not qualified: it cannot authorize human exposure." % (
            name, k, "measured" if measured else "literature or datasheet, NOT measured",
            f0, z_in, Path(base_path).name))
    return prof


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("transducer")
    ap.add_argument("--z-in-ohm", type=float, default=50.0)
    ap.add_argument("--base", default=str(FW / "profiles" / "bench_example.json"))
    ap.add_argument("--out", default=str(FW / "profiles"))
    a = ap.parse_args()
    prof = derive(a.transducer, a.z_in_ohm, a.base)
    out = Path(a.out) / (slug(a.transducer) + "_unqualified.json")
    out.write_text(json.dumps(prof, indent=2) + "\n", encoding="utf-8")
    print(out)
    print("pressure_squared_mpa2_per_w =", prof["pressure_squared_mpa2_per_w"], "| intensity_wcm2_per_w =", prof["intensity_wcm2_per_w"],
          "| frequency_hz =", prof["frequency_hz"])


if __name__ == "__main__":
    main()
