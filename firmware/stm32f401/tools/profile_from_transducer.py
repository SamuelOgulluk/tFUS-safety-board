"""Derive an unqualified firmware calibration profile from a GUI_tfus transducer JSON.

Structure of this file:
1. `ProfileDeriver` — loads a transducer from `software/GUI_tfus/safety/transducers/`
   and FDA limits from `software/GUI_tfus/safety/fda_limits.json`, computes the two
   acoustic calibration constants using `software/GUI_tfus/python/safety_metrics.SafetyMetrics`,
   and merges them onto a base electrical profile (always `qualified = false`).
2. Module-level `derive()` helper and CLI entry point `main()`.

Physical conversion (peak drive V_pk, input resistance R_in, peak pressure p = k * V_pk):
    P [W] = V_pk^2 / (2 * R_in)
    pressure_squared_mpa2_per_w = p^2 / P = (k / 1000)^2 * 2 * R_in
    intensity_wcm2_per_w        = SafetyMetrics.calc_isppa(sqrt(p^2/P), rho, c)

Usage:
    python tools/profile_from_transducer.py "BrainSonix 30 mm" [--z-in-ohm 50]
"""

import argparse
import json
import math
import re
import sys
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
FW = HERE.parent
GUI_ROOT = FW.parent.parent / "software" / "GUI_tfus"
GUI_SAFETY = GUI_ROOT / "safety"
GUI_PYTHON = GUI_ROOT / "python"

if str(GUI_PYTHON) not in sys.path:
    sys.path.insert(0, str(GUI_PYTHON))

import safety
from safety_metrics import SafetyMetrics


# =============================================================================
# 1. Firmware profile derivation from GUI transducer definitions
# =============================================================================

class ProfileDeriver:
    """Builds an unqualified STM32 calibration profile using the GUI's transducer catalog and SafetyMetrics."""

    def __init__(self, transducers_path=GUI_SAFETY / "transducers", limits_path=GUI_SAFETY / "fda_limits.json"):
        """Bind the deriver to the GUI transducer folder (or file) and FDA limits JSON."""
        self.transducers_path = Path(transducers_path)
        self.limits_path = Path(limits_path)

    @staticmethod
    def slug(name):
        """Convert a transducer display name into a lowercase filesystem-safe identifier."""
        return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")

    def derive(self, name, z_in_ohm, base_path):
        """Derive a firmware profile dict for transducer `name` assuming input resistance `z_in_ohm`."""
        transducers = safety.TransducerCatalog(self.transducers_path).load()
        limits = safety.load_limits(self.limits_path)

        entry = next((item for item in transducers if item["name"] == name), None)
        if entry is None:
            available = ", ".join(item["name"] for item in transducers)
            raise SystemExit(f"Unknown transducer {name!r}. Available: {available}")

        k = entry.get("kpa_per_v")
        f0 = entry.get("f0_mhz")
        if not k or k <= 0 or not f0 or f0 <= 0 or z_in_ohm <= 0:
            raise SystemExit("kpa_per_v, f0_mhz and --z-in-ohm must be positive numbers")

        # Single source of truth for acoustic intensity per electrical watt in free-field water.
        rho = limits["medium"]["rho_kg_m3"]
        c = limits["medium"]["c_m_s"]
        p2_per_w = (k / 1000.0) ** 2 * 2.0 * z_in_ohm
        intensity_per_w = SafetyMetrics.calc_isppa(math.sqrt(p2_per_w), rho, c)

        base = json.loads(Path(base_path).read_text(encoding="utf-8-sig"))
        profile = dict(base)
        ident = zlib.crc32(f"{name}|{k}|{z_in_ohm}".encode()) or 1
        measured = bool(entry.get("measured"))

        profile.update({
            "id": ident,
            "qualified": False,
            "calibration_id": "DERIVED-UNQUALIFIED-" + self.slug(name).upper(),
            "frequency_hz": int(round(f0 * 1e6)),
            "pressure_squared_mpa2_per_w": round(p2_per_w, 6),
            "intensity_wcm2_per_w": round(intensity_per_w, 6),
            "mi_limit": limits["limits"]["mi"]["max"],
            "isppa_limit": limits["limits"]["isppa"]["max"],
            # Firmware stores ISPTA in W/cm^2 while GUI fda_limits.json stores mW/cm^2.
            "ispta_limit": limits["limits"]["ispta"]["max"] / 1000.0,
        })
        profile["qualification"] = {key: False for key in base.get("qualification", {})}
        profile["notes"] = (
            f"Derived from software/GUI_tfus/safety/transducers/ for '{name}': k={k:g} kPa/V "
            f"({'measured' if measured else 'literature or datasheet, NOT measured'}), f0={f0:g} MHz, "
            f"assumed input resistance {z_in_ohm:g} ohm (not measured). Acoustic coefficients computed "
            f"in free-field water via SafetyMetrics. All board/detector coefficients are copied from "
            f"{Path(base_path).name} and keep its status. Not qualified: it cannot authorize human exposure."
        )
        return profile


# =============================================================================
# 2. Compatibility helper and CLI entry point
# =============================================================================

slug = ProfileDeriver.slug


def derive(name, z_in, base_path, transducers_path=GUI_SAFETY / "transducers", limits_path=GUI_SAFETY / "fda_limits.json"):
    """Derive one unqualified firmware calibration profile dictionary."""
    return ProfileDeriver(transducers_path, limits_path).derive(name, z_in, base_path)


def main():
    """CLI entry point writing `<slug>_unqualified.json` into the firmware profiles directory."""
    parser = argparse.ArgumentParser()
    parser.add_argument("transducer")
    parser.add_argument("--z-in-ohm", type=float, default=50.0)
    parser.add_argument("--base", default=str(FW / "profiles" / "bench_example.json"))
    parser.add_argument("--out", default=str(FW / "profiles"))
    args = parser.parse_args()

    profile = derive(args.transducer, args.z_in_ohm, args.base)
    out = Path(args.out) / (slug(args.transducer) + "_unqualified.json")
    out.write_text(json.dumps(profile, indent=2) + "\n", encoding="utf-8")
    print(out)
    print(
        "pressure_squared_mpa2_per_w =", profile["pressure_squared_mpa2_per_w"],
        "| intensity_wcm2_per_w =", profile["intensity_wcm2_per_w"],
        "| frequency_hz =", profile["frequency_hz"],
    )


if __name__ == "__main__":
    main()
