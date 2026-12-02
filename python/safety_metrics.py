"""Physical calculations for the three FDA acoustic safety metrics: MI, ISPPA, and ISPTA.

Structure of this file:
1. Core physical formulas (`calc_mi`, `calc_isppa`, `calc_ispta`) — kept short
   and direct so each equation can be audited at a glance.
2. Auxiliary validation and acoustic helpers (`is_finite`, `derating_factor`,
   `derated_pressure_mpa`, `duty_cycle`, and domain checks) — single source of
   truth shared with `safety.py`.

Physical model (FDA Track 3 non-ophthalmic; IEC 62127-1 / IEC 62359):
- Locally plane progressive sinusoidal wave at the acoustic focus.
- Symmetric peak pressure (peak rarefactional pressure p_r = p_peak).
- Rectangular pulse envelope (conservative upper bound for Tukey-windowed pulses).
- Optional exponential tissue derating at alpha dB/(cm*MHz) applied to acoustic
  pressure before computing MI, ISPPA, and ISPTA:
      p_derated = p_water * 10 ** (-alpha * f0_mhz * depth_cm / 20)
"""

import math

__all__ = ("SafetyMetrics", "calc_mi", "calc_isppa", "calc_ispta")


class SafetyMetrics:
    """Groups the three FDA acoustic safety calculations (MI, ISPPA, ISPTA) and their input guards."""

    # =========================================================================
    # 1. Core physical formulas
    # =========================================================================

    @classmethod
    def calc_mi(cls, peak_pressure_mpa, f0_mhz, *, depth_cm=0.0, alpha_db_cm_mhz=0.3):
        """Compute the Mechanical Index MI (dimensionless).

        Physical equation:
            MI = p_derated [MPa] / sqrt(f0 [MHz])

        Parameters:
            peak_pressure_mpa: Peak rarefactional pressure in water at the focus (MPa, >= 0).
            f0_mhz: Ultrasound center frequency (MHz, > 0).
            depth_cm: Derating depth (cm, >= 0). Use 0.0 for free-field water.
            alpha_db_cm_mhz: Attenuation coefficient (dB/(cm*MHz), >= 0; FDA default 0.3).
        """
        f0 = cls._check_positive(f0_mhz, "f0_mhz")
        p_derated = cls.derated_pressure_mpa(peak_pressure_mpa, f0, depth_cm, alpha_db_cm_mhz)

        return p_derated / math.sqrt(f0)

    @classmethod
    def calc_isppa(cls, peak_pressure_mpa, rho_kg_m3, c_m_s, *, f0_mhz=None, depth_cm=0.0, alpha_db_cm_mhz=0.3):
        """Compute the Spatial-Peak Pulse-Average Intensity ISPPA (W/cm^2).

        Physical equations (locally plane sinusoidal wave, rectangular pulse):
            p_Pa = p_derated [MPa] * 1e6
            I_SPPA [W/m^2]  = p_Pa^2 / (2 * rho * c)
            I_SPPA [W/cm^2] = I_SPPA [W/m^2] / 1e4

        Parameters:
            peak_pressure_mpa: Peak acoustic pressure in water at the focus (MPa, >= 0).
            rho_kg_m3: Medium density (kg/m^3, > 0; water at 20 C = 998).
            c_m_s: Speed of sound in the medium (m/s, > 0; water at 20 C = 1482).
            f0_mhz: Ultrasound center frequency (MHz, > 0; required when depth_cm > 0).
            depth_cm: Derating depth (cm, >= 0). Use 0.0 for free-field water.
            alpha_db_cm_mhz: Attenuation coefficient (dB/(cm*MHz), >= 0; FDA default 0.3).
        """
        rho, c = cls._check_medium(rho_kg_m3, c_m_s)
        p_derated = cls.derated_pressure_mpa(peak_pressure_mpa, f0_mhz, depth_cm, alpha_db_cm_mhz)

        p_pa = p_derated * 1e6
        intensity_w_m2 = (p_pa ** 2) / (2.0 * rho * c)
        return intensity_w_m2 / 1e4

    @classmethod
    def calc_ispta(cls, peak_pressure_mpa, rho_kg_m3, c_m_s, prf_hz, pulse_ms, *, f0_mhz=None, depth_cm=0.0, alpha_db_cm_mhz=0.3):
        """Compute the Spatial-Peak Temporal-Average Intensity ISPTA (mW/cm^2).

        Physical equations (averaged over one pulse repetition period):
            duty_cycle = prf_hz * (pulse_ms / 1000)
            I_SPTA [mW/cm^2] = I_SPPA [W/cm^2] * duty_cycle * 1000

        Parameters:
            peak_pressure_mpa: Peak acoustic pressure in water at the focus (MPa, >= 0).
            rho_kg_m3: Medium density (kg/m^3, > 0; water at 20 C = 998).
            c_m_s: Speed of sound in the medium (m/s, > 0; water at 20 C = 1482).
            prf_hz: Pulse repetition frequency (Hz, >= 0).
            pulse_ms: Pulse duration (ms, >= 0; must satisfy prf_hz * pulse_ms / 1000 <= 1).
            f0_mhz: Ultrasound center frequency (MHz, > 0; required when depth_cm > 0).
            depth_cm: Derating depth (cm, >= 0). Use 0.0 for free-field water.
            alpha_db_cm_mhz: Attenuation coefficient (dB/(cm*MHz), >= 0; FDA default 0.3).
        """
        duty = cls.duty_cycle(prf_hz, pulse_ms)
        isppa_w_cm2 = cls.calc_isppa(
            peak_pressure_mpa,
            rho_kg_m3,
            c_m_s,
            f0_mhz=f0_mhz,
            depth_cm=depth_cm,
            alpha_db_cm_mhz=alpha_db_cm_mhz,
        )

        return isppa_w_cm2 * duty * 1000.0

    # =========================================================================
    # 2. Auxiliary validation and acoustic helpers
    # =========================================================================

    @staticmethod
    def is_finite(value):
        """Return True for real finite ints/floats (rejects bool, NaN, and +/-inf)."""
        return not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(value)

    @classmethod
    def _check_finite(cls, value, name):
        """Verify that `value` is a real finite number and return it as a float."""
        if not cls.is_finite(value):
            raise ValueError(f"{name} must be a finite number, got {value!r}.")
        return float(value)

    @classmethod
    def _check_positive(cls, value, name):
        """Verify that `value` is finite and strictly positive (> 0)."""
        number = cls._check_finite(value, name)
        if number <= 0:
            raise ValueError(f"{name} must be positive, got {number}.")
        return number

    @classmethod
    def _check_non_negative(cls, value, name):
        """Verify that `value` is finite and non-negative (>= 0)."""
        number = cls._check_finite(value, name)
        if number < 0:
            raise ValueError(f"{name} must be non-negative, got {number}.")
        return number

    @classmethod
    def _check_medium(cls, rho_kg_m3, c_m_s):
        """Validate acoustic medium density (kg/m^3) and speed of sound (m/s)."""
        rho = cls._check_positive(rho_kg_m3, "rho_kg_m3")
        c = cls._check_positive(c_m_s, "c_m_s")
        return rho, c

    @classmethod
    def duty_cycle(cls, prf_hz, pulse_ms):
        """Validate PRF (Hz) and pulse duration (ms), then return duty cycle in [0, 1]."""
        prf = cls._check_non_negative(prf_hz, "prf_hz")
        pulse = cls._check_non_negative(pulse_ms, "pulse_ms")
        duty = prf * pulse / 1000.0
        if duty > 1.0:
            raise ValueError(
                f"Duty cycle exceeds 1 ({duty:.6g}): pulse_ms ({pulse}) > 1000 / prf_hz ({prf})."
            )
        return duty

    @classmethod
    def derating_factor(cls, f0_mhz, depth_cm=0.0, alpha_db_cm_mhz=0.3):
        """Compute the FDA exponential amplitude attenuation factor in (0, 1].

        Attenuation law:
            factor = 10 ** (-alpha * f0 * z / 20)
        (Dividing by 20 for pressure amplitude corresponds to dividing by 10 for intensity.)
        """
        z = cls._check_non_negative(depth_cm, "depth_cm")
        alpha = cls._check_non_negative(alpha_db_cm_mhz, "alpha_db_cm_mhz")

        # Require a valid frequency whenever non-zero derating attenuation is requested.
        if f0_mhz is not None:
            f0 = cls._check_positive(f0_mhz, "f0_mhz")
        elif z > 0 and alpha > 0:
            raise ValueError("f0_mhz is required and must be positive when depth_cm > 0.")
        else:
            return 1.0

        # No attenuation in free-field water (depth == 0) or when alpha == 0.
        if z == 0 or alpha == 0:
            return 1.0
        return 10.0 ** (-alpha * f0 * z / 20.0)

    @classmethod
    def derated_pressure_mpa(cls, peak_pressure_mpa, f0_mhz=None, depth_cm=0.0, alpha_db_cm_mhz=0.3):
        """Validate peak water pressure (MPa) and apply the FDA exponential derating factor."""
        p = cls._check_non_negative(peak_pressure_mpa, "peak_pressure_mpa")
        return p * cls.derating_factor(f0_mhz, depth_cm, alpha_db_cm_mhz)


# Module-level shortcuts pointing directly to the three physical class methods.
calc_mi = SafetyMetrics.calc_mi
calc_isppa = SafetyMetrics.calc_isppa
calc_ispta = SafetyMetrics.calc_ispta
