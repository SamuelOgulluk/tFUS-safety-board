"""Fit bench electrical calibration data (J1/J2, normal/sensitive ranges) to a profile JSON.

Structure of this file:
1. CSV schema and group validation constants.
2. `ElectricalCalibrationFitter` — validates monotonic fast-path peak readings
   with uncertainty envelopes and fits linear RMS detector curves (`V_mv = a*sqrt(P) + b`).
3. Module-level `fit()` helper and CLI entry point.

Important: input voltages are measured at the comparator input relative to `VBIAS_RF`.
Electrical fitting alone NEVER qualifies a profile (`qualified` is always forced `false`).
"""

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

import numpy as np

# =============================================================================
# 1. CSV schema and fitting requirements
# =============================================================================

FIELDS = [
    "channel",
    "range",
    "frequency_hz",
    "power_w",
    "fast_peak_v",
    "rms_mv",
    "fast_uncertainty_v",
    "rms_uncertainty_mv",
]

REQUIRED_GROUPS = frozenset({(1, 0), (1, 1), (2, 0), (2, 1)})
MIN_POINTS_PER_GROUP = 4
MIN_TOTAL_ROWS = len(REQUIRED_GROUPS) * MIN_POINTS_PER_GROUP

DEFAULT_BASE_PROFILE = Path(__file__).resolve().parents[1] / "profiles" / "bench_example.json"


# =============================================================================
# 2. ElectricalCalibrationFitter
# =============================================================================

class ElectricalCalibrationFitter:
    """Computes conservative electrical gain/RMS bounds from bench CSV measurements."""

    @staticmethod
    def _group_measurements(rows, expected_frequency_hz):
        """Validate CSV rows and partition them by `(channel, range)`."""
        if len(rows) < MIN_TOTAL_ROWS:
            raise ValueError("Need >=4 distinct powers for each of J1/J2 and range 0/1")

        groups = {}
        for row in rows:
            channel = int(row["channel"])
            gain_range = int(row["range"])
            freq_hz = int(row["frequency_hz"])

            if channel not in (1, 2) or gain_range not in (0, 1):
                raise ValueError("channel=1/2, range=0/1")

            values = [float(row[key]) for key in FIELDS[3:]]
            if not all(math.isfinite(val) for val in values) or any(val <= 0.0 for val in values):
                raise ValueError("Positive finite measurements and uncertainty bounds required")

            if freq_hz != expected_frequency_hz:
                raise ValueError("Profile and every measurement must use the same frequency")

            groups.setdefault((channel, gain_range), []).append(values)

        if set(groups) != REQUIRED_GROUPS:
            raise ValueError("All four channel/range groups required")

        return groups

    def fit(self, rows, base_profile, threshold_error_v):
        """Fit fast-path lower envelopes and RMS linear regressions onto `base_profile`."""
        if not math.isfinite(threshold_error_v) or threshold_error_v <= 0.0:
            raise ValueError("A positive evidenced threshold error bound is required")

        groups = self._group_measurements(rows, base_profile["frequency_hz"])
        profile = json.loads(json.dumps(base_profile))
        summaries = []

        # 1. Fast comparator path: conservative lower envelope `min((V_peak - unc) / sqrt(P))`.
        for (channel, gain_range), points in sorted(groups.items()):
            distinct_powers = {point[0] for point in points}
            if len(distinct_powers) < MIN_POINTS_PER_GROUP:
                raise ValueError("Need four distinct measured powers per group")

            data = np.asarray(sorted(points))
            sqrt_p = np.sqrt(data[:, 0])
            peaks_v = data[:, 1]
            fast_unc_v = data[:, 3]

            if np.any(np.diff(peaks_v) <= 0.0):
                raise ValueError("Non-monotonic fast measurements")

            gain_lower = float(np.min((peaks_v - fast_unc_v) / sqrt_p))
            gain_upper = float(np.max((peaks_v + fast_unc_v) / sqrt_p))
            if gain_lower <= 0.0:
                raise ValueError("Uncertainty exceeds signal; unusable calibration")

            profile["fast_min_v_sqrtw"][channel - 1][gain_range] = gain_lower
            summaries.append({
                "channel": channel,
                "range": gain_range,
                "measured_power_span_w": [float(data[0, 0]), float(data[-1, 0])],
                "gain_lower_v_sqrtw": gain_lower,
                "gain_upper_v_sqrtw": gain_upper,
                "scope": (
                    "Envelope of measured points only; interpolation, temperature "
                    "and pulse validation still required"
                ),
            })

        # 2. RMS detector path (ADL5511): least-squares fit + worst-case additive error.
        for channel in (1, 2):
            combined = np.asarray(groups[(channel, 0)] + groups[(channel, 1)])
            sqrt_p = np.sqrt(combined[:, 0])
            rms_mv = combined[:, 2]
            rms_unc_mv = combined[:, 4]

            design = np.column_stack((sqrt_p, np.ones(len(sqrt_p))))
            slope_a, offset_b = np.linalg.lstsq(design, rms_mv, rcond=None)[0]
            if slope_a <= 0.0 or offset_b < 0.0:
                raise ValueError("Nonphysical RMS fit")

            max_residual_mv = float(np.max(np.abs(rms_mv - (slope_a * sqrt_p + offset_b)) + rms_unc_mv))
            profile["rms_a_mv_sqrtw"][channel - 1] = float(slope_a)
            profile["rms_b_mv"][channel - 1] = float(offset_b)
            profile["rms_error_mv"][channel - 1] = max_residual_mv
            profile["fast_error_v"][channel - 1] = float(threshold_error_v)

        # Electrical measurements alone can never mark a profile production-usable.
        profile["qualified"] = False
        profile["qualification"] = {key: False for key in profile["qualification"]}
        profile["calibration_id"] = "ELECTRICAL-CANDIDATE-UNQUALIFIED"
        profile["notes"] = (
            "Electrical bench fit only. Sampled bounds do not certify interpolation, "
            "temperature, acoustic constants, pulses or stop latency. Production use remains rejected."
        )
        return profile, summaries


# =============================================================================
# 3. Module-level helper and CLI entry point
# =============================================================================

def fit(rows, base, threshold_error_v):
    """Fit electrical calibration rows onto `base` profile and return `(profile, summaries)`."""
    return ElectricalCalibrationFitter().fit(rows, base, threshold_error_v)


def main():
    """CLI entry point supporting `--template` or `--measurements ... --output ...`."""
    parser = argparse.ArgumentParser(description="Fit electrical bench data to a firmware profile.")
    parser.add_argument("--template", type=Path, help="Write an empty measurement CSV template and exit.")
    parser.add_argument("--measurements", type=Path, help="Input CSV of bench measurements.")
    parser.add_argument("--threshold-error-v", type=float, help="Comparator threshold error bound [V].")
    parser.add_argument("--base", type=Path, default=DEFAULT_BASE_PROFILE, help="Base profile JSON.")
    parser.add_argument("--output", type=Path, help="Output unqualified profile JSON path.")
    args = parser.parse_args()

    if args.template:
        with args.template.open("w", newline="", encoding="utf-8") as handle:
            csv.writer(handle).writerow(FIELDS)
        return

    if not args.measurements or not args.output or args.threshold_error_v is None:
        parser.error("Need --measurements --threshold-error-v --output")

    with args.measurements.open(encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))

    base = json.loads(args.base.read_text(encoding="utf-8-sig"))
    profile, summary = fit(rows, base, args.threshold_error_v)

    digest_hex = hashlib.sha256(args.measurements.read_bytes()).hexdigest()
    profile["id"] = int(digest_hex[:8], 16) or 1

    args.output.write_text(json.dumps(profile, indent=2), encoding="utf-8")
    evidence = {
        "measurement_sha256": digest_hex,
        "groups": summary,
        "qualified": False,
    }
    args.output.with_suffix(".evidence.json").write_text(json.dumps(evidence, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
