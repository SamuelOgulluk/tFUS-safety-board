"""Generate the read-only C calibration structure (`profile.c`) from a profile JSON.

Structure of this file:
1. Qualification requirements and field classification constants.
2. `CalibrationProfileGenerator` — validates profile identity, qualification
   evidence, and numeric finiteness before emitting ASCII C11 source code.
3. Module-level `generate()` helper and CLI entry point.

Important: this generator never approves or qualifies a calibration automatically;
a profile with `qualified: true` is rejected unless every required bench and
acoustic qualification flag is explicitly `true`.
"""

import argparse
import hashlib
import json
import math
from pathlib import Path

# =============================================================================
# 1. Qualification checklist and C field type sets
# =============================================================================

# All six verification records required before a profile may carry FW_CAL_QUALIFIED.
REQ = [
    "electrical_calibration",
    "acoustic_calibration",
    "pulse_response",
    "worst_case_stop_latency",
    "timebase_and_capture",
    "rail_and_threshold_readback",
]

# Fields emitted as unsigned 32-bit integer literals (`<N>u`) in `fw_calibration`.
INTEGER_FIELDS = frozenset({
    "id",
    "frequency_hz",
    "response_guard_us",
    "capture_edge_guard_us",
})

# Metadata keys present in the JSON file that are not members of `fw_calibration`.
METADATA_FIELDS = frozenset({
    "qualified",
    "calibration_id",
    "notes",
    "qualification",
})

MAX_PROFILE_ID = 2 ** 32


# =============================================================================
# 2. CalibrationProfileGenerator
# =============================================================================

class CalibrationProfileGenerator:
    """Validates a JSON calibration profile and renders `const fw_calibration fw_profile`."""

    @staticmethod
    def _format_c_float(value):
        """Format a finite Python number or nested list into C11 `float` literal syntax."""
        if isinstance(value, list):
            inner = ", ".join(CalibrationProfileGenerator._format_c_float(item) for item in value)
            return "{" + inner + "}"
        if isinstance(value, bool):
            raise ValueError("Boolean in a numeric calibration field")
        if not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ValueError("Non-finite calibration coefficient")

        rendered = format(value, ".10g")
        suffix = "f" if ("." in rendered or "e" in rendered) else ".0f"
        return rendered + suffix

    @staticmethod
    def _validate_profile(profile):
        """Enforce explicit qualification evidence and valid 32-bit profile identity."""
        qualified = profile.get("qualified") is True
        if qualified:
            records = profile.get("qualification", {})
            if not all(records.get(key) is True for key in REQ):
                raise ValueError(
                    "Qualified builds need all explicit bench/acoustic qualification records"
                )

        profile_id = profile.get("id")
        if (
            not profile.get("calibration_id")
            or isinstance(profile_id, bool)
            or not isinstance(profile_id, int)
            or not (0 < profile_id < MAX_PROFILE_ID)
        ):
            raise ValueError("Missing profile identity")

        return qualified

    def generate(self, source_path, output_path):
        """Read JSON from `source_path`, write `output_path` (`profile.c`), and return metadata."""
        src = Path(source_path)
        profile = json.loads(src.read_text(encoding="utf-8-sig"))
        qualified = self._validate_profile(profile)

        lines = [
            '#include "safety_core.h"',
            f"/* {profile['calibration_id']}; qualified={qualified} */",
            "const fw_calibration fw_profile = {",
        ]

        for key, value in profile.items():
            if key in METADATA_FIELDS:
                continue
            if key in INTEGER_FIELDS:
                lines.append(f"    .{key} = {value}u,")
            else:
                lines.append(f"    .{key} = {self._format_c_float(value)},")

        flag_macro = "FW_CAL_QUALIFIED" if qualified else "FW_CAL_BENCH"
        lines.append(f"    .flags = {flag_macro}")
        lines.append("};")

        Path(output_path).write_text("\n".join(lines) + "\n", encoding="ascii")
        return {
            "source": str(src),
            "sha256": hashlib.sha256(src.read_bytes()).hexdigest(),
            "qualified": qualified,
            "id": profile["id"],
            "calibration_id": profile["calibration_id"],
        }


# =============================================================================
# 3. Module-level helper and CLI entry point
# =============================================================================

def generate(source, out):
    """Generate `profile.c` from `source` JSON and return its metadata dictionary."""
    return CalibrationProfileGenerator().generate(source, out)


def main():
    """CLI entry point: `calibration_profile.py <source.json> <output.c>`."""
    parser = argparse.ArgumentParser(description="Generate read-only C calibration file from JSON.")
    parser.add_argument("source", help="Input calibration profile JSON.")
    parser.add_argument("output", help="Output C source file path (e.g. build/profile.c).")
    args = parser.parse_args()
    print(json.dumps(generate(args.source, args.output), indent=2))


if __name__ == "__main__":
    main()
