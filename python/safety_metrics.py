"""Core acoustic safety metric calculations: MI, ISPPA, and ISPTA.

This module intentionally contains only the physical calculation functions for
the three FDA Track 3 acoustic safety quantities, with strict input validation
and explicit units in every parameter name.

Physical definitions and assumptions (FDA Track 3 non-ophthalmic; IEC 62127-1 /
IEC 62359):
- Locally plane progressive sinusoidal wave at the focus.
- Symmetric peak pressure (peak rarefactional pressure p_r = p_peak).
- Rectangular pulse envelope (conservative upper bound for Tukey-windowed pulses).
- Optional exponential derating at alpha dB/(cm*MHz) applied to acoustic
  pressure before computing MI, ISPPA, and ISPTA:
      p_derated = p_water * 10 ** (-alpha * f0_mhz * depth_cm / 20)
  which scales intensity by:
      I_derated = I_water * 10 ** (-alpha * f0_mhz * depth_cm / 10).
"""

import math

__all__ = ("mi", "isppa", "ispta")


def _require_finite(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number, got {value!r}.")
    return float(value)


def _derated_pressure_mpa(peak_pressure_mpa, f0_mhz, depth_cm, alpha_db_cm_mhz):
    p = _require_finite(peak_pressure_mpa, "peak_pressure_mpa")
    z = _require_finite(depth_cm, "depth_cm")
    alpha = _require_finite(alpha_db_cm_mhz, "alpha_db_cm_mhz")
    if p < 0:
        raise ValueError(f"peak_pressure_mpa must be non-negative, got {p}.")
    if z < 0:
        raise ValueError(f"depth_cm must be non-negative, got {z}.")
    if alpha < 0:
        raise ValueError(f"alpha_db_cm_mhz must be non-negative, got {alpha}.")
    if f0_mhz is not None:
        f0 = _require_finite(f0_mhz, "f0_mhz")
        if f0 <= 0:
            raise ValueError(f"f0_mhz must be positive, got {f0}.")
    elif z > 0 and alpha > 0:
        raise ValueError("f0_mhz is required and must be positive when depth_cm > 0.")
    else:
        return p
    if z == 0 or alpha == 0:
        return p
    return p * (10.0 ** (-alpha * f0 * z / 20.0))


def mi(peak_pressure_mpa, f0_mhz, *, depth_cm=0.0, alpha_db_cm_mhz=0.3):
    """Mechanical Index (dimensionless).

    Formula:
        MI = p_r,derated [MPa] / sqrt(f0 [MHz])

    Parameters:
        peak_pressure_mpa: Peak rarefactional pressure in water at the focus (MPa, >= 0).
        f0_mhz: Ultrasound center frequency (MHz, > 0).
        depth_cm: Derating depth (cm, >= 0). Use 0.0 for free-field water.
        alpha_db_cm_mhz: Attenuation coefficient (dB/(cm*MHz), >= 0; FDA default 0.3).
    """
    f0 = _require_finite(f0_mhz, "f0_mhz")
    if f0 <= 0:
        raise ValueError(f"f0_mhz must be positive, got {f0}.")
    p_derated = _derated_pressure_mpa(peak_pressure_mpa, f0, depth_cm, alpha_db_cm_mhz)
    return p_derated / math.sqrt(f0)


def isppa(peak_pressure_mpa, rho_kg_m3, c_m_s, *, f0_mhz=None, depth_cm=0.0, alpha_db_cm_mhz=0.3):
    """Spatial-Peak Pulse-Average Intensity (W/cm^2).

    Formula (locally plane progressive sinusoidal wave, rectangular pulse):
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
    rho = _require_finite(rho_kg_m3, "rho_kg_m3")
    c = _require_finite(c_m_s, "c_m_s")
    if rho <= 0:
        raise ValueError(f"rho_kg_m3 must be positive, got {rho}.")
    if c <= 0:
        raise ValueError(f"c_m_s must be positive, got {c}.")
    p_derated = _derated_pressure_mpa(peak_pressure_mpa, f0_mhz, depth_cm, alpha_db_cm_mhz)
    p_pa = p_derated * 1e6
    intensity_w_m2 = (p_pa ** 2) / (2.0 * rho * c)
    return intensity_w_m2 / 1e4


def ispta(peak_pressure_mpa, rho_kg_m3, c_m_s, prf_hz, pulse_ms, *, f0_mhz=None, depth_cm=0.0, alpha_db_cm_mhz=0.3):
    """Spatial-Peak Temporal-Average Intensity over a pulse train (mW/cm^2).

    Formula:
        duty_cycle = prf_hz * (pulse_ms / 1000)          in [0, 1]
        I_SPTA [mW/cm^2] = I_SPPA [W/cm^2] * duty_cycle * 1000

    Parameters:
        peak_pressure_mpa: Peak acoustic pressure in water at the focus (MPa, >= 0).
        rho_kg_m3: Medium density (kg/m^3, > 0; water at 20 C = 998).
        c_m_s: Speed of sound in the medium (m/s, > 0; water at 20 C = 1482).
        prf_hz: Pulse repetition frequency (Hz, >= 0).
        pulse_ms: Pulse duration (ms, >= 0). Must satisfy prf_hz * pulse_ms / 1000 <= 1.
        f0_mhz: Ultrasound center frequency (MHz, > 0; required when depth_cm > 0).
        depth_cm: Derating depth (cm, >= 0). Use 0.0 for free-field water.
        alpha_db_cm_mhz: Attenuation coefficient (dB/(cm*MHz), >= 0; FDA default 0.3).
    """
    prf = _require_finite(prf_hz, "prf_hz")
    pulse = _require_finite(pulse_ms, "pulse_ms")
    if prf < 0:
        raise ValueError(f"prf_hz must be non-negative, got {prf}.")
    if pulse < 0:
        raise ValueError(f"pulse_ms must be non-negative, got {pulse}.")
    duty_cycle = prf * pulse / 1000.0
    if duty_cycle > 1.0:
        raise ValueError(f"Duty cycle exceeds 1 ({duty_cycle:.6g}): pulse_ms ({pulse}) > 1000 / prf_hz ({prf}).")
    pulse_avg_w_cm2 = isppa(
        peak_pressure_mpa,
        rho_kg_m3,
        c_m_s,
        f0_mhz=f0_mhz,
        depth_cm=depth_cm,
        alpha_db_cm_mhz=alpha_db_cm_mhz,
    )
    return pulse_avg_w_cm2 * duty_cycle * 1000.0
