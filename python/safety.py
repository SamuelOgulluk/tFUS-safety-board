"""FDA acoustic limits in free-field water, optionally derated, independent of the subject."""

import json
import math
from pathlib import Path

import safety_metrics

ROOT = Path(__file__).resolve().parent.parent
LIMITS_FILE = ROOT / "safety" / "fda_limits.json"
TRANSDUCERS_FILE = ROOT / "safety" / "transducers.json"
KEYS = ("mi", "isppa", "ispta")
TRANSDUCER_VALUES = ("f0_mhz", "kpa_per_v", "focal_mm", "aperture_mm")


def load_limits(path=LIMITS_FILE):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def load_transducers(path=TRANSDUCERS_FILE):
    """Transducers of the file; a missing or non-positive value becomes None. Raises ValueError on a bad file."""
    with open(path, encoding="utf-8") as handle:
        entries = json.load(handle)["transducers"]
    found = []
    for index, entry in enumerate(entries, start=1):
        name = str(entry.get("name") or "").strip()
        if not name:
            raise ValueError(f"transducer {index} has no name")
        item = {"name": name}
        for key in TRANSDUCER_VALUES:
            value = entry.get(key)
            if value is not None and not isinstance(value, (int, float)):
                raise ValueError(f"{name}: {key} must be a number or null")
            item[key] = float(value) if value is not None and math.isfinite(value) and value > 0 else None
        measured = entry.get("kpa_per_v_measured", False)
        if not isinstance(measured, bool):
            raise ValueError(f"{name}: kpa_per_v_measured must be true or false")
        item["measured"] = measured
        item["source"] = str(entry.get("source") or "")
        if item["f0_mhz"] is None:
            raise ValueError(f"{name}: f0_mhz must be a positive number")
        found.append(item)
    if not found:
        raise ValueError("no transducer in the file")
    return found


def _finite(value):
    return not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(value)


def evaluate(protocol, limits):
    """Metrics, drive ceilings and verdict for one protocol in water."""
    rho = limits["medium"]["rho_kg_m3"]
    c = limits["medium"]["c_m_s"]
    lim = limits["limits"]
    f = protocol["f0_mhz"]
    k = protocol["sensitivity_kpa_v"]
    drive = protocol["drive_v"]
    prf = protocol["prf_hz"]
    pulse = protocol["pulse_ms"]
    duration = protocol["duration_s"]
    depth = protocol.get("depth_cm", 0.0)
    margin = protocol["margin_pct"]
    alpha = limits.get("derating_db_cm_mhz", 0.3)

    errors = []
    if not (_finite(rho) and rho > 0 and _finite(c) and c > 0):
        errors.append("Medium density and speed of sound must be positive.")
    if not (_finite(alpha) and alpha >= 0):
        errors.append("Derating attenuation cannot be negative.")
    for key in KEYS:
        if not (_finite(lim[key]["max"]) and lim[key]["max"] > 0):
            errors.append(f"FDA limit for {key} must be positive.")
    if not (_finite(f) and f > 0):
        errors.append("f0 must be positive.")
    if not (_finite(k) and k > 0):
        errors.append("Enter the pressure per volt measured with the hydrophone.")
    if not (_finite(drive) and drive >= 0):
        errors.append("Transducer voltage cannot be negative.")
    duty = prf * pulse / 1000 if (_finite(prf) and _finite(pulse)) else math.nan
    if not (_finite(prf) and prf > 0 and _finite(pulse) and pulse > 0):
        errors.append("PRF and pulse duration must be positive.")
    elif duty > 1:
        errors.append("The pulse is longer than the PRF period.")
    if not (_finite(duration) and duration > 0):
        errors.append("The sonication duration must be positive.")
    if not (_finite(depth) and depth >= 0):
        errors.append("The derating depth cannot be negative.")
    if not (_finite(margin) and 0 <= margin < 100):
        errors.append("The margin must be between 0 and 100 %.")

    pressure = k * drive / 1000 if (_finite(k) and k >= 0 and _finite(drive) and drive >= 0) else math.nan
    factor = (
        10 ** (-alpha * f * depth / 20)
        if (_finite(alpha) and alpha >= 0 and _finite(f) and f >= 0 and _finite(depth) and depth >= 0)
        else math.nan
    )
    derated = pressure * factor if (_finite(pressure) and _finite(factor)) else math.nan

    if not errors:
        values = {
            "mi": safety_metrics.mi(pressure, f, depth_cm=depth, alpha_db_cm_mhz=alpha),
            "isppa": safety_metrics.isppa(pressure, rho, c, f0_mhz=f, depth_cm=depth, alpha_db_cm_mhz=alpha),
            "ispta": safety_metrics.ispta(pressure, rho, c, prf, pulse, f0_mhz=f, depth_cm=depth, alpha_db_cm_mhz=alpha),
        }
        pmax = {
            "mi": lim["mi"]["max"] * math.sqrt(f) / factor,
            "isppa": math.sqrt(lim["isppa"]["max"] * 1e4 * 2 * rho * c) / 1e6 / factor,
            "ispta": math.sqrt(lim["ispta"]["max"] / 1000 * 1e4 * 2 * rho * c / duty) / 1e6 / factor,
        }
        vmax = {key: pmax[key] * 1000 / k for key in KEYS}
        ratio = {key: values[key] / lim[key]["max"] for key in KEYS}
        binding = min(KEYS, key=lambda key: vmax[key])
        v_limit = vmax[binding]
        v_threshold = v_limit * (1 - margin / 100)
        if math.isfinite(v_threshold):
            v_threshold = math.floor(round(v_threshold * 100, 6)) / 100
    else:
        values = {key: math.nan for key in KEYS}
        pmax = {key: math.nan for key in KEYS}
        vmax = {key: math.nan for key in KEYS}
        ratio = {key: math.nan for key in KEYS}
        binding = KEYS[0]
        v_limit = math.nan
        v_threshold = math.nan

    failures = []
    if not errors:
        for key in KEYS:
            if values[key] > lim[key]["max"]:
                failures.append(f"{lim[key]['label']} {values[key]:.4g} exceeds {lim[key]['max']:.4g} {lim[key]['unit']}.")
        if drive > v_threshold:
            failures.append(f"Drive {drive:.2f} V is above {v_threshold:.2f} V, where a FDA limit is exceeded.")

    pulses = round(prf * duration) if (_finite(prf) and prf >= 0 and _finite(duration) and duration >= 0) else 0
    return {
        "duty": duty,
        "pressure_mpa": pressure,
        "derated_mpa": derated,
        "derating": factor,
        **values,
        "pulses": pulses,
        "ratio": ratio,
        "pmax_mpa": pmax,
        "vmax": vmax,
        "binding": binding,
        "v_limit": v_limit,
        "v_threshold": v_threshold,
        "errors": errors,
        "failures": failures,
        "ok": not errors and not failures,
    }
