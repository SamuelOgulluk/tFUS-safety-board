"""Bench calibrations of the safety board: fits, acceptance checks, step specs, and JSON storage.

Structure of this file:
1. Constants and live telemetry extractor (`live_values`, `field`).
2. `CalibrationFitter` — least-squares RMS detector fit and fast-comparator gain bounds.
3. `CalibrationChecks` — pass/fail evaluators for each bench calibration procedure.
4. Step definitions (`STEPS`, `STEP`).
5. `Store` — atomic JSON persistence and unqualified firmware profile candidate export.
6. Module-level compatibility aliases used by `calibration_view.py` and tests.

No Qt is imported here so every calculation is tested headlessly.
"""

import json
import math
import os
import tempfile
from datetime import datetime
from pathlib import Path

import numpy as np

# =============================================================================
# 1. Constants and live telemetry extraction
# =============================================================================

ROOT = Path(__file__).resolve().parent.parent
CAL_FILE = ROOT / "safety" / "calibrations.json"
CANDIDATE_FILE = ROOT / "safety" / "profile_candidate.json"
BASE_PROFILE = ROOT.parent.parent / "firmware" / "stm32f401" / "profiles" / "bench_example.json"
VERSION = 1
BIAS_V = 1.25                 # RF bias voltage of the comparator inputs
LSB_MV = 3000 / 4096          # MCP3208 12-bit step with 3.000 V reference
FAST_UNCERTAINTY_V = 0.010    # DAC readback tolerance used as trip-point uncertainty
MIN_POINTS = 4

LIVE = {
    "ch0_mv": "RMS detector J1 (MCP3208 CH0), mV",
    "ch1_mv": "RMS detector J2 (MCP3208 CH1), mV",
    "thr1_v": "J1 high threshold readback (CH2), V",
    "thr2_v": "J2 high threshold readback (CH4), V",
    "v5": "5 V rail (CH6), V",
    "v33": "3.3 V rail (CH7), V",
}


def live_values(status):
    """Extract live calibration quantities (mV and V) from one decoded board telemetry frame."""
    codes = status["codes"]
    volts = [c * 3.0 / 4096 for c in codes]
    return {
        "ch0_mv": volts[0] * 1000,
        "ch1_mv": volts[1] * 1000,
        "thr1_v": volts[2],
        "thr2_v": volts[4],
        "v5": volts[6] * 2,
        "v33": volts[7] * 2,
    }


def field(key, text, unit, default, low, high, tip="", live=None, choices=None):
    """Build one form-field descriptor dictionary used by `CalibrationPanel`."""
    return {
        "key": key, "text": text, "unit": unit, "default": default,
        "min": low, "max": high, "tip": tip, "live": live, "choices": choices,
    }


# =============================================================================
# 2. Curve fits (RMS detector and fast over-voltage comparator)
# =============================================================================

class CalibrationFitter:
    """Computes electrical bench calibration fits from captured (power, voltage) points."""

    @staticmethod
    def distinct_powers(points):
        """Return sorted unique power levels (W) rounded to 9 decimals."""
        return sorted({round(p["power_w"], 9) for p in points})

    @staticmethod
    def parse_points(points, keys):
        """Filter and convert point dicts to float values for all required `keys`."""
        return [{k: float(p[k]) for k in keys} for p in points if all(k in p for k in keys)]

    @classmethod
    def fit_rms(cls, points):
        """Fit `V_RMS [mV] = a * sqrt(P [W]) + b` by least squares on one coupler channel."""
        if len(cls.distinct_powers(points)) < MIN_POINTS:
            return {"ok": False, "why": f"Need at least {MIN_POINTS} distinct powers (have {len(cls.distinct_powers(points))})."}
        if any(p["power_w"] <= 0 or p["rms_mv"] <= 0 for p in points):
            return {"ok": False, "why": "Powers and detector voltages must be positive."}

        x = np.sqrt([p["power_w"] for p in points])
        y = np.array([p["rms_mv"] for p in points])
        a, b = np.linalg.lstsq(np.column_stack((x, np.ones(len(x)))), y, rcond=None)[0]
        error = float(np.max(np.abs(y - (a * x + b))) + LSB_MV)
        if a <= 0 or b < 0:
            return {"ok": False, "a": float(a), "b": float(b), "why": "Non-physical fit (a must be positive, b not negative)."}
        return {"ok": True, "a_mv_sqrtw": float(a), "b_mv": float(b), "error_mv": error, "n": len(points)}

    @classmethod
    def fit_fast(cls, points):
        """Compute lower/upper gain bounds (V/sqrt(W)) for each `(channel, range)` comparator group."""
        groups = {}
        for p in points:
            groups.setdefault((int(p["channel"]), int(p["range"])), []).append(p)
        out = {}
        for key in ((1, 0), (1, 1), (2, 0), (2, 1)):
            rows = sorted(groups.get(key, []), key=lambda p: p["power_w"])
            name = f"J{key[0]} range {key[1]}"
            if len(cls.distinct_powers(rows)) < MIN_POINTS:
                out[key] = {"ok": False, "why": f"{name}: need {MIN_POINTS} distinct powers (have {len(cls.distinct_powers(rows))})."}
                continue
            power = np.array([p["power_w"] for p in rows])
            peak = np.array([p["threshold_v"] - BIAS_V for p in rows])
            if np.any(power <= 0) or np.any(peak <= 0):
                out[key] = {"ok": False, "why": f"{name}: powers and trip voltages above the bias must be positive."}
                continue
            if np.any(np.diff(peak) <= 0):
                out[key] = {"ok": False, "why": f"{name}: trip voltage must increase with power."}
                continue
            x = np.sqrt(power)
            lower = float(np.min((peak - FAST_UNCERTAINTY_V) / x))
            upper = float(np.max((peak + FAST_UNCERTAINTY_V) / x))
            if lower <= 0:
                out[key] = {"ok": False, "why": f"{name}: uncertainty exceeds the signal."}
                continue
            out[key] = {
                "ok": True,
                "lower_v_sqrtw": lower,
                "upper_v_sqrtw": upper,
                "span_w": [float(power[0]), float(power[-1])],
            }
        return out


# =============================================================================
# 3. Acceptance evaluators for each calibration step
# =============================================================================

class CalibrationChecks:
    """Pass/fail acceptance evaluators returning `(ok, summary_lines, result_dict)`."""

    @staticmethod
    def orientation(v, points):
        """Check that forward coupler J1 rises > 30 mV and reflected J2 rises < 25 % of J1."""
        rise0 = v["sig_ch0_mv"] - v["base_ch0_mv"]
        rise1 = v["sig_ch1_mv"] - v["base_ch1_mv"]
        lines = [f"J1 detector rise {rise0:.1f} mV, J2 detector rise {rise1:.1f} mV."]
        ok = rise0 > 30 and rise1 < 0.25 * rise0
        lines.append(
            "J1 and J2 are connected the right way round." if ok else
            "J1 must rise by more than 30 mV and J2 by less than a quarter of it: check the coupler cables."
        )
        return ok, lines, {"rise_j1_mv": rise0, "rise_j2_mv": rise1}

    @staticmethod
    def noise(v, points):
        """Check that comparator input noise peaks stay strictly below 50 mV on both channels."""
        peaks = (v["j1_pk_mv"], v["j2_pk_mv"])
        ok = max(peaks) < 50
        lines = [
            f"Noise J1 {v['j1_rms_mv']:.1f} mV RMS, {v['j1_pk_mv']:.0f} mV peak; "
            f"J2 {v['j2_rms_mv']:.1f} mV RMS, {v['j2_pk_mv']:.0f} mV peak."
        ]
        lines.append("Peaks below 50 mV." if ok else "A peak is 50 mV or more: improve the grounding or shielding before going on.")
        return ok, lines, {k: v[k] for k in ("j1_rms_mv", "j1_pk_mv", "j2_rms_mv", "j2_pk_mv")}

    @staticmethod
    def rms(v, points):
        """Fit `V = a sqrt(P) + b` on both J1 and J2 channels from captured points."""
        result, ok, lines = {}, True, []
        for channel in (1, 2):
            rows = CalibrationFitter.parse_points(
                [p for p in points if int(p.get("channel", 0)) == channel],
                ("power_w", "rms_mv"),
            )
            fit = CalibrationFitter.fit_rms(rows)
            if fit["ok"]:
                result[f"j{channel}"] = fit
                lines.append(
                    f"J{channel}: a = {fit['a_mv_sqrtw']:.2f} mV/sqrt(W), b = {fit['b_mv']:.2f} mV, "
                    f"error {fit['error_mv']:.2f} mV ({fit['n']} points)."
                )
            else:
                ok = False
                lines.append(f"J{channel}: {fit['why']}")
        return ok, lines, result

    @staticmethod
    def fast(v, points):
        """Compute fast comparator gain bounds across all 4 (channel, range) groups."""
        rows = CalibrationFitter.parse_points(points, ("channel", "range", "power_w", "threshold_v"))
        fits = CalibrationFitter.fit_fast(rows)
        ok, lines, result = True, [], {}
        for (ch, rng), fit in fits.items():
            if fit["ok"]:
                result[f"j{ch}_r{rng}"] = fit
                lines.append(
                    f"J{ch} range {rng}: gain {fit['lower_v_sqrtw']:.4f} to {fit['upper_v_sqrtw']:.4f} "
                    f"V/sqrt(W) over {fit['span_w'][0]:g} to {fit['span_w'][1]:g} W."
                )
            else:
                ok = False
                lines.append(fit["why"])
        return ok, lines, result

    @staticmethod
    def window(v, points):
        """Verify that the RF-activity window clears comparator input noise by at least 10 mV."""
        margin = v["window_mv"] - v["noise_pk_mv"]
        ok = margin >= 10
        lines = [f"Window +/-{v['window_mv']:.0f} mV, noise peaks {v['noise_pk_mv']:.0f} mV: margin {margin:.0f} mV."]
        lines.append("The window is above the noise." if ok else "Margin below 10 mV: raise RV1, or reduce the noise.")
        return ok, lines, {"window_mv": v["window_mv"], "margin_mv": margin}

    @staticmethod
    def pulse(v, points):
        """Verify 50 us burst energy agreement within +/-10 % of the bench reference."""
        error = 100 * (v["measured_uj"] - v["reference_uj"]) / v["reference_uj"] if v["reference_uj"] else math.inf
        ok = abs(error) <= 10
        lines = [f"Pulse energy error {error:+.1f} % against the reference."]
        lines.append("Within 10 %." if ok else "Outside 10 %: check the detector response time and the profile coefficients.")
        return ok, lines, {"error_percent": error}

    @staticmethod
    def rails(v, points):
        """Verify 5 V and 3.3 V ADC rail readbacks within +/-2 % of multimeter readings."""
        ok, lines, result = True, [], {}
        for key, name in (("v5", "5 V"), ("v33", "3.3 V")):
            reading, reference = v[f"{key}_gui"], v[f"{key}_dmm"]
            gain = reference / reading if reading else math.nan
            err = 100 * (reading - reference) / reference if reference else math.nan
            good = abs(err) <= 2
            ok &= good
            result[key] = {"gain": gain, "error_percent": err}
            lines.append(f"{name}: board reads {reading:.3f} V, meter {reference:.3f} V, error {err:+.2f} % (gain {gain:.4f}).")
        lines.append("Both rails within 2 %." if ok else "A rail reading is more than 2 % off: check the divider and the ADC reference.")
        return ok, lines, result

    @staticmethod
    def threshold(v, points):
        """Verify J1/J2 high threshold DAC readbacks within +/-10 mV of the multimeter."""
        ok, lines, result = True, [], {}
        for key, name in (("thr1", "J1 high"), ("thr2", "J2 high")):
            diff = (v[f"{key}_gui"] - v[f"{key}_dmm"]) * 1000
            good = abs(diff) <= 10
            ok &= good
            result[key] = {"difference_mv": diff}
            lines.append(f"{name}: readback differs from the meter by {diff:+.1f} mV.")
        lines.append("Within the 10 mV readback tolerance." if ok else "More than 10 mV: the firmware would fault (DAC) while configured.")
        return ok, lines, result

    @staticmethod
    def transducer(v, points):
        """Validate hydrophone transducer sensitivity (kPa/V) and frequency (MHz) are positive."""
        ok = v["kpa_per_v"] > 0 and v["f0_mhz"] > 0
        lines = [f"Sensitivity {v['kpa_per_v']:.1f} kPa/V at {v['f0_mhz']:.3f} MHz (hydrophone measurement, drive into the real load)."]
        lines.append("Copy the value into the transducer list and mark it as measured." if ok else "Enter a positive sensitivity and frequency.")
        return ok, lines, {"kpa_per_v": v["kpa_per_v"], "f0_mhz": v["f0_mhz"]}

    @staticmethod
    def cutoff(v, points):
        """Verify break-before-make switch dead-time, Vds < 80 % of 600 V rating, and RF shutoff."""
        gap_ok = v["gap_ns"] > 0
        vds_ok = v["vds_v"] < 0.8 * 600
        stop_ok = v["rf_off_us"] > 0
        lines = [
            f"Series opens {v['gap_ns']:.0f} ns before the shunt closes; peak drain-source {v['vds_v']:.0f} V "
            f"(600 V rating); RF off {v['rf_off_us']:.2f} us after Blanking falls."
        ]
        if not gap_ok:
            lines.append("The shunt must close after the series switch has opened.")
        if not vds_ok:
            lines.append("Peak drain-source voltage above 80 % of the 600 V rating.")
        return gap_ok and vds_ok and stop_ok, lines, {k: v[k] for k in ("gap_ns", "vds_v", "rf_off_us")}


# =============================================================================
# 4. Bench calibration procedure specifications
# =============================================================================

STEPS = [
    {"id": "orientation", "title": "J1 / J2 orientation", "needs_rf": True, "eval": CalibrationChecks.orientation,
     "goal": "Confirm that forward and reflected samples reach the right detector.",
     "guide": ["Connect the generator through the amplifier to the dummy load, with nothing else on the coupler.",
               "With RF off, press Capture on both baseline values.",
               "Send a known CW signal (a few watts into the dummy load) and press Capture on both signal values.",
               "Only the J1 detector (CH0) should rise. If J2 rises, the coupler is reversed."],
     "fields": [field("base_ch0_mv", "J1 detector, RF off", "mV", 0, 0, 3000, live="ch0_mv"),
                field("base_ch1_mv", "J2 detector, RF off", "mV", 0, 0, 3000, live="ch1_mv"),
                field("sig_ch0_mv", "J1 detector, CW on J1", "mV", 0, 0, 3000, live="ch0_mv"),
                field("sig_ch1_mv", "J2 detector, CW on J1", "mV", 0, 0, 3000, live="ch1_mv")]},
    {"id": "noise", "title": "Comparator input noise", "needs_rf": False, "eval": CalibrationChecks.noise,
     "goal": "Measure the noise that the RF-activity window and the thresholds must clear.",
     "guide": ["Power the board and configure nothing; RF off.",
               "Probe the comparator input of J1 (R10 pad 2) and of J2 (TP29) with a scope, 20 MHz bandwidth, ground spring.",
               "Record the RMS value and the largest peak over a few seconds for each channel.",
               "Peaks must stay below 50 mV."],
     "fields": [field("j1_rms_mv", "J1 noise RMS", "mV", 0, 0, 1000), field("j1_pk_mv", "J1 noise peak", "mV", 0, 0, 1000),
                field("j2_rms_mv", "J2 noise RMS", "mV", 0, 0, 1000), field("j2_pk_mv", "J2 noise peak", "mV", 0, 0, 1000)]},
    {"id": "rms", "title": "RMS detector fit (a, b)", "needs_rf": True, "eval": CalibrationChecks.rms,
     "goal": "Find the coefficients of V = a sqrt(P) + b of each RMS detector.",
     "guide": ["Use CW into the dummy load and a calibrated power meter.",
               "For each channel, set at least four distinct power levels (for example 0.1, 1, 10 and 100 W on J1; scale for J2).",
               "At each level read the power on the meter, enter it, press Capture to take the detector voltage, then Add point.",
               "Press Compute: the fit and its error appear. The error includes one ADC step."],
     "fields": [field("channel", "Channel", "", 1, 1, 2, choices=[1, 2]),
                field("power_w", "Reference power", "W", 1.0, 0.0001, 1000),
                field("rms_mv", "Detector voltage", "mV", 0, 0, 3000, live="channel_rms")],
     "points": ("channel", "power_w", "rms_mv")},
    {"id": "fast", "title": "Fast comparator trip", "needs_rf": True, "eval": CalibrationChecks.fast,
     "goal": "Find the power that trips each comparator for a given threshold, per channel and range.",
     "guide": ["Use CW into the dummy load, with the board configured by the console for the range under test.",
               "Start well below the threshold and raise the power until the comparator trips (OV input). Note the power on the meter.",
               "Press Capture to take the threshold readback (CH2 for J1, CH4 for J2), then Add point.",
               "Repeat at four power levels for each of the four channel and range groups (J1 and J2, range 0 and 1).",
               "Press Compute. The gain bounds are written to the profile candidate."],
     "fields": [field("channel", "Channel", "", 1, 1, 2, choices=[1, 2]),
                field("range", "Range (0 normal, 1 sensitive)", "", 0, 0, 1, choices=[0, 1]),
                field("power_w", "Power at trip", "W", 1.0, 0.0001, 1000),
                field("threshold_v", "High threshold readback", "V", 1.25, 0, 3, live="channel_thr")],
     "points": ("channel", "range", "power_w", "threshold_v")},
    {"id": "window", "title": "RF-activity window (RV1)", "needs_rf": False, "eval": CalibrationChecks.window,
     "goal": "Set the activity window just above the noise.",
     "guide": ["With RF off, adjust RV1 so that the window around 1.25 V is just above the noise peaks measured earlier.",
               "Read the resulting window half-width (+/-29 to +/-86 mV range) through the DETECT message (V_DET_HI_MON).",
               "Enter the half-width and the noise peak."],
     "fields": [field("window_mv", "Window half-width", "mV", 29, 0, 200), field("noise_pk_mv", "Noise peak", "mV", 0, 0, 200)]},
    {"id": "pulse", "title": "50 us pulse energy", "needs_rf": True, "eval": CalibrationChecks.pulse,
     "goal": "Check that the detector follows short pulses.",
     "guide": ["Send 50 us bursts at a known level into the dummy load.",
               "Measure the energy of one burst with the reference (scope on the dummy load, or calibrated meter).",
               "Take the energy that the board reports for the same burst, then compare."],
     "fields": [field("measured_uj", "Energy reported by the board", "uJ", 1, 0, 1e6),
                field("reference_uj", "Reference energy", "uJ", 1, 0.0001, 1e6)]},
    {"id": "rails", "title": "Rail and ADC readings", "needs_rf": False, "eval": CalibrationChecks.rails,
     "goal": "Compare the rail readings of the board with a multimeter.",
     "guide": ["Measure the 5 V and 3.3 V rails with a multimeter at the test points.",
               "Press Capture for the board reading, and type the meter value."],
     "fields": [field("v5_gui", "5 V, board reading", "V", 5, 0, 8, live="v5"), field("v5_dmm", "5 V, meter", "V", 5, 0.1, 8),
                field("v33_gui", "3.3 V, board reading", "V", 3.3, 0, 8, live="v33"), field("v33_dmm", "3.3 V, meter", "V", 3.3, 0.1, 8)]},
    {"id": "threshold", "title": "Threshold DAC readback", "needs_rf": False, "eval": CalibrationChecks.threshold,
     "goal": "Check the readback of the high thresholds against a meter.",
     "guide": ["Configure the board from the console so the DACs are programmed.",
               "Measure the high threshold of J1 and J2 at the comparator inputs with a multimeter.",
               "Press Capture for the readback and type the meter value."],
     "fields": [field("thr1_gui", "J1 high, readback", "V", 1.25, 0, 3, live="thr1_v"), field("thr1_dmm", "J1 high, meter", "V", 1.25, 0, 3),
                field("thr2_gui", "J2 high, readback", "V", 1.25, 0, 3, live="thr2_v"), field("thr2_dmm", "J2 high, meter", "V", 1.25, 0, 3)]},
    {"id": "cutoff", "title": "Cut-off sequence (scope)", "needs_rf": True, "eval": CalibrationChecks.cutoff,
     "goal": "Record the measured timing and stress of the transducer cut-off.",
     "guide": ["Use a 50 ohm dummy load, never the transducer, and raise the power in steps up to 100 W.",
               "Scope the gate-source voltages of the series and shunt switches when Blanking falls: record the time between series open and shunt close.",
               "Record the peak drain-source voltage, and the time from the fall of Blanking until the RF is off at the output."],
     "fields": [field("gap_ns", "Series open to shunt close", "ns", 0, -1000, 100000), field("vds_v", "Peak drain-source", "V", 0, 0, 1000),
                field("rf_off_us", "Blanking fall to RF off", "us", 0, 0, 1000)]},
    {"id": "transducer", "title": "Transducer sensitivity", "needs_rf": True, "eval": CalibrationChecks.transducer,
     "goal": "Measure the pressure per volt of the real transducer.",
     "guide": ["Immerse the transducer in a water tank with a calibrated hydrophone at the focus.",
               "Drive it at low level and read the focal pressure and the drive voltage.",
               "Enter the sensitivity (kPa per volt) and the frequency used."],
     "fields": [field("kpa_per_v", "Sensitivity", "kPa/V", 100, 0, 10000), field("f0_mhz", "Frequency", "MHz", 0.5, 0.01, 10)]},
]
STEP = {s["id"]: s for s in STEPS}


# =============================================================================
# 5. Persistent calibration record store
# =============================================================================

def blank_file():
    """Return an empty versioned calibration record structure."""
    return {"version": VERSION, "updated": None, "steps": {}, "history": []}


class Store:
    """Persists bench calibration steps to JSON and exports unqualified firmware profile candidates."""

    def __init__(self, path=CAL_FILE):
        """Initialize the store pointing at `path` (not loaded until `load()` is called)."""
        self.path = Path(path)
        self.data = blank_file()
        self.error = ""

    def load(self):
        """Load calibration records from disk; leaves corrupt files untouched until next save."""
        self.error = ""
        if not self.path.exists():
            self.data = blank_file()
            return False
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(data, dict) or not isinstance(data.get("steps"), dict):
                raise ValueError("no 'steps' table")
            data.setdefault("history", [])
            self.data = data
            return True
        except (OSError, ValueError) as err:
            self.error = f"{self.path.name} unreadable ({err}); starting empty, the file is left untouched until a step is saved."
            self.data = blank_file()
            return False

    def record(self, step_id):
        """Return the saved record dictionary for `step_id`, or None if not yet recorded."""
        return self.data["steps"].get(step_id)

    def save_step(self, step_id, values, points, verdict, lines, result, profile_id=None, note=""):
        """Store one evaluated step, append to history, and atomically write the JSON file."""
        now = datetime.now().astimezone().isoformat(timespec="seconds")
        self.data["steps"][step_id] = {
            "date": now, "verdict": "pass" if verdict else "fail", "values": values,
            "points": points, "result": result, "summary": lines, "note": note,
            "firmware_profile_id": profile_id,
        }
        self.data["history"].append({
            "date": now, "step": step_id, "verdict": "pass" if verdict else "fail", "summary": lines,
        })
        self.data["updated"] = now
        self.write()

    def clear_step(self, step_id):
        """Delete a saved step record, append a 'cleared' history entry, and persist."""
        if step_id in self.data["steps"]:
            del self.data["steps"][step_id]
            self.data["history"].append({
                "date": datetime.now().astimezone().isoformat(timespec="seconds"),
                "step": step_id, "verdict": "cleared", "summary": [],
            })
            self.write()

    def write(self):
        """Atomically write `self.data` via a sibling temporary file."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=self.path.parent, prefix=".cal_", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(self.data, handle, indent=2, ensure_ascii=False)
            os.replace(tmp, self.path)
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)

    def status(self, step_id):
        """Return `'pass'`, `'fail'`, or `'todo'` for `step_id`."""
        record = self.record(step_id)
        return record["verdict"] if record else "todo"

    def counts(self):
        """Return `(passed_steps, total_steps)` across all defined bench procedures."""
        done = sum(1 for s in STEPS if self.status(s["id"]) == "pass")
        return done, len(STEPS)

    def rms_coefficients(self, channel):
        """Return `(a_mv_sqrtw, b_mv)` of the saved passing RMS fit on channel 1|2, or None."""
        record = self.record("rms")
        fit = (record or {}).get("result", {}).get(f"j{channel}")
        return (fit["a_mv_sqrtw"], fit["b_mv"]) if record and record["verdict"] == "pass" and fit else None

    def calibrated_power(self, channel, rms_mv):
        """Convert a detector voltage (mV) to RF power (W) using the saved RMS fit, or None."""
        coefficients = self.rms_coefficients(channel)
        if coefficients is None:
            return None
        a, b = coefficients
        return max(rms_mv - b, 0.0) ** 2 / (a * a)

    def export_profile(self, base=BASE_PROFILE, out=CANDIDATE_FILE):
        """Write an unqualified firmware profile candidate from the saved RMS and fast fits."""
        rms, fast = self.record("rms"), self.record("fast")
        if not rms or rms["verdict"] != "pass" or not fast or fast["verdict"] != "pass":
            raise ValueError("The RMS fit and the fast comparator steps must both be saved and passed first.")
        profile = json.loads(Path(base).read_text(encoding="utf-8-sig"))
        for channel in (1, 2):
            fit = rms["result"][f"j{channel}"]
            profile["rms_a_mv_sqrtw"][channel - 1] = fit["a_mv_sqrtw"]
            profile["rms_b_mv"][channel - 1] = fit["b_mv"]
            profile["rms_error_mv"][channel - 1] = fit["error_mv"]
            profile["fast_error_v"][channel - 1] = FAST_UNCERTAINTY_V
            for rng in (0, 1):
                profile["fast_min_v_sqrtw"][channel - 1][rng] = fast["result"][f"j{channel}_r{rng}"]["lower_v_sqrtw"]
        profile["qualified"] = False
        profile["qualification"] = {k: False for k in profile.get("qualification", {})}
        profile["calibration_id"] = "GUI-CALIBRATION-CANDIDATE-UNQUALIFIED"
        profile["notes"] = (
            "Electrical bench fit made with the console. Not qualified: acoustic constants, pulse response, "
            "stop latency and temperature are not covered. The firmware rejects it for human use."
        )
        Path(out).write_text(json.dumps(profile, indent=2), encoding="utf-8")
        return Path(out)


# =============================================================================
# 6. Module-level compatibility aliases
# =============================================================================

distinct_powers = CalibrationFitter.distinct_powers
parse_points = CalibrationFitter.parse_points
fit_rms = CalibrationFitter.fit_rms
fit_fast = CalibrationFitter.fit_fast
ev_orientation = CalibrationChecks.orientation
ev_noise = CalibrationChecks.noise
ev_rms = CalibrationChecks.rms
ev_fast = CalibrationChecks.fast
ev_window = CalibrationChecks.window
ev_pulse = CalibrationChecks.pulse
ev_rails = CalibrationChecks.rails
ev_threshold = CalibrationChecks.threshold
ev_transducer = CalibrationChecks.transducer
ev_cutoff = CalibrationChecks.cutoff
