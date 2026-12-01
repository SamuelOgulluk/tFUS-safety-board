"""Monte-Carlo tolerance analysis of the tFUS Safety Board (schematic of 24 Nov 2026).
Run from the project root:  python hardware/simulation/models/tolerances/run_tolerances.py
Outputs: results.json, results_tables.tex (included in the documentation), plots in documentation/board_documentation/figures/.
Every tolerance and every datasheet range is an explicit assumption listed in ASSUMPTIONS (and in the documentation chapter)."""
import json, math, numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

N = 200000
rng = np.random.default_rng(20261124)
OUT = 'hardware/simulation/results/tolerances_20261124/'
FIG = 'documentation/board_documentation/figures/'
R_ = {}


def U(a, b, n=N):
    return rng.uniform(a, b, n)


def res(v, tol):                 # resistor: nominal * uniform(+-tol)
    return v * U(1 - tol, 1 + tol)


def cap(v, kind):
    if kind == 'C0G':
        return v * U(.95, 1.05)
    if kind == 'X7R':            # 10 % + temperature + DC bias derating
        return v * U(.75, 1.10)
    if kind == 'X7R16':          # 1 uF / 16 V at 3.3 V bias
        return v * U(.65, 1.10)


def stats(x):
    return dict(nom=None, mean=float(np.mean(x)), sd=float(np.std(x)), p001=float(np.percentile(x, .1)), p999=float(np.percentile(x, 99.9)),
                min=float(np.min(x)), max=float(np.max(x)))


ASSUMPTIONS = [
    "Resistors: Yageo RT0603BRD / Bourns CRT0603-BY = 0.1 %, Yageo RC0603FR / Vishay CRCW = 1 % (uniform distribution inside the tolerance band).",
    "Capacitors: KEMET C0603...J...G (C0G) +-5 %; X7R parts -25 % / +10 % (tolerance, temperature and DC bias); 1 uF 16 V X7R -35 % / +10 %.",
    "REF3025 and REF3030: +-0.2 % initial accuracy (A grade), drift ignored.",
    "Supervisor threshold accuracy (datasheets): TPS3808G01 +-2 %, TPS3702 +-0.9 % (window set +-2 % with SET high), TPS3700 +-1 %; eFuse TPS25963x OVLO 1.17 to 1.22 V; eFuse current limit +-9 % (datasheet table at 0.25 A, 0.125 A and 1 A).",
    "74LVC1G17 / 74LVC1G14 Schmitt thresholds: min/max of the TI datasheet tables (SCES351Y, SCES218AA) at 3 V and 4.5 V, interpolated linearly at the actual logic supply (about 3.3 V): VT+ 1.6 to 2.1 V, VT- 1.0 to 1.4 V (read in the PDF).",
    "Logic supply 3.3 V +-5 %; gate propagation 5 ns (negligible).",
    "Isolated gate driver + MOSFET response: STGAP2S propagation 50 to 90 ns (datasheet, measured at VDD = 5 V) plus 10 to 40 ns for the MOSFET gate (assumption); 60 to 130 ns in total, independent for each switch.",
    "Fast diode discharge of D6 / D12 (shunt opens, dummy closes): 40 to 140 ns (LTspice nominal 98 and 82 ns).",
    "TLV3502 input offset +-6.5 mV max and 6 mV hysteresis (datasheet; +-3 mV added to the offset budget, total +-9.5 mV); DAC80504 total unadjusted error +-0.1 % FSR max (+-2.5 mV, datasheet).",
    "Regulators (datasheets): TSR 0.5-2465 output +-3 %; U7 feedback voltage 1.228 to 1.252 V; MIC5239-3.3 output +-1 % at 25 C and +-2 % over -40 to 125 C (+-2 %, used here); Nucleo ADC reference corrected by VREFINT (+-0.5 %).",
]
R_['assumptions'] = ASSUMPTIONS

# ------------------------------------------------------------------ 1. cut-off timing
Vdd = 3.3 * U(.95, 1.05)
fr = (Vdd - 3.0) / 1.5          # linear interpolation between the 3 V and 4.5 V rows of the datasheet tables


def thr(a3, b3, a45, b45):
    lo = a3 + fr * (a45 - a3)
    hi = b3 + fr * (b45 - b3)
    return lo + rng.uniform(0, 1, N) * (hi - lo)


VTp = thr(1.48, 1.92, 2.19, 2.74)    # SN74LVC1G17 VT+ (U93, U94)
VTn = thr(0.89, 1.20, 1.51, 1.97)    # SN74LVC1G17 VT-
VTp2 = thr(1.50, 1.87, 2.16, 2.74)   # SN74LVC1G14 VT+ (U101, dummy load)
drv_s, drv_h, drv_d = U(60, 130) * 1e-9, U(60, 130) * 1e-9, U(60, 130) * 1e-9
fast_d = U(40, 140) * 1e-9


def cutoff(C182, C184, C198, R183=1e3, R184=1e3, R189=1e3):
    r183, r184, r189 = res(R183, .01), res(R184, .01), res(R189, .01)
    c182, c184, c198 = cap(C182, 'C0G'), cap(C184, 'C0G'), cap(C198, 'C0G')
    # Blanking falls
    t_so = r183 * c182 * np.log(Vdd / VTn) + drv_s                 # series opens (C182 discharges to VT-)
    t_sc = r184 * c184 * np.log(Vdd / (Vdd - VTp)) + drv_h         # shunt closes (C184 charges to VT+)
    t_dc = fast_d + drv_d                                           # dummy closes (D12 fast)
    # Blanking rises
    t_so2 = fast_d + drv_h                                           # shunt opens (D6 fast)
    t_sc2 = r183 * c182 * np.log(Vdd / (Vdd - VTp)) + drv_s         # series closes (C182 charges to VT+)
    t_do2 = r189 * c198 * np.log(Vdd / (Vdd - VTp2)) + drv_d        # dummy opens (C198 charges to VT+)
    return dict(series_open=t_so, shunt_close=t_sc, dummy_close=t_dc, shunt_open=t_so2, series_close=t_sc2, dummy_open=t_do2,
                gap_cut=t_sc - t_so, gap_resume=t_sc2 - t_so2, gap_dummy=t_do2 - t_sc2)


variants = {'C182 = 1.5 nF, C184 = 2.2 nF, C198 = 2.2 nF': (1.5e-9, 2.2e-9, 2.2e-9),
            'C182 = 1.0 nF, C184 = 2.2 nF, C198 = 2.2 nF': (1.0e-9, 2.2e-9, 2.2e-9),
            'C182 = 1.2 nF, C184 = 3.3 nF, C198 = 3.3 nF (fitted)': (1.2e-9, 3.3e-9, 3.3e-9)}
cut = {}
for k, (a, b, c_) in variants.items():
    d = cutoff(a, b, c_)
    cut[k] = {m: stats(v * 1e9) for m, v in d.items()}
    cut[k]['gap_min_ns'] = float(np.min(d['gap_cut']) * 1e9)
    cut[k]['P_overlap_cut'] = float(np.mean(d['gap_cut'] <= 0))
    cut[k]['P_gap_below_150ns'] = float(np.mean(d['gap_cut'] < 150e-9))
    cut[k]['P_resume_order_violation'] = float(np.mean(d['gap_resume'] <= 0))
    cut[k]['P_dummy_not_last'] = float(np.mean(d['gap_dummy'] <= 0))
R_['cutoff'] = cut
import math

# ---- deterministic corners of the cut-off timing (all extremes together)
import itertools


def corners(C182, C184, C198):
    names = ('dummy_close', 'series_open', 'shunt_close', 'shunt_open', 'series_close', 'dummy_open')
    ev_min = {n: 1e9 for n in names}
    ev_max = {n: 0.0 for n in names}
    out = dict(gap_cut=1e9, gap_resume=1e9, gap_dummy=1e9, series_open_max=0, series_open_min=1e9, shunt_close_max=0, shunt_close_min=1e9)
    for r183, c182, r184, c184, r189, c198, vdd, vtp_hi, vtn_hi, vtp2_hi, ds, dh, dd, fd in itertools.product((.99, 1.01), (.95, 1.05), (.99, 1.01), (.95, 1.05), (.99, 1.01), (.95, 1.05), (3.135, 3.465), (0, 1), (0, 1), (0, 1), (60e-9, 130e-9), (60e-9, 130e-9), (60e-9, 130e-9), (40e-9, 140e-9)):
        f = (vdd - 3.0) / 1.5
        vtp = (1.48 + f * (2.19 - 1.48)) + vtp_hi * ((1.92 + f * (2.74 - 1.92)) - (1.48 + f * (2.19 - 1.48)))
        vtn = (0.89 + f * (1.51 - 0.89)) + vtn_hi * ((1.20 + f * (1.97 - 1.20)) - (0.89 + f * (1.51 - 0.89)))
        vtp2 = (1.50 + f * (2.16 - 1.50)) + vtp2_hi * ((1.87 + f * (2.74 - 1.87)) - (1.50 + f * (2.16 - 1.50)))
        t_dc = fd + dd
        t_so = 1e3 * r183 * C182 * c182 * math.log(vdd / vtn) + ds
        t_sc = 1e3 * r184 * C184 * c184 * math.log(vdd / (vdd - vtp)) + dh
        t_so2 = fd + dh
        t_sc2 = 1e3 * r183 * C182 * c182 * math.log(vdd / (vdd - vtp)) + ds
        t_do2 = 1e3 * r189 * C198 * c198 * math.log(vdd / (vdd - vtp2)) + dd
        for n, v in zip(names, (t_dc, t_so, t_sc, t_so2, t_sc2, t_do2)):
            ev_min[n] = min(ev_min[n], v)
            ev_max[n] = max(ev_max[n], v)
        out['gap_cut'] = min(out['gap_cut'], t_sc - t_so)
        out['gap_resume'] = min(out['gap_resume'], t_sc2 - t_so2)
        out['gap_dummy'] = min(out['gap_dummy'], t_do2 - t_sc2)
        out['series_open_max'] = max(out['series_open_max'], t_so); out['series_open_min'] = min(out['series_open_min'], t_so)
        out['shunt_close_max'] = max(out['shunt_close_max'], t_sc); out['shunt_close_min'] = min(out['shunt_close_min'], t_sc)
    res = {k: v * 1e9 for k, v in out.items()}
    res['ev_min_ns'] = {n: v * 1e9 for n, v in ev_min.items()}
    res['ev_max_ns'] = {n: v * 1e9 for n, v in ev_max.items()}
    return res


R_['cutoff_corners'] = {k: corners(*v) for k, v in variants.items()}
cur = cutoff(*variants['C182 = 1.5 nF, C184 = 2.2 nF, C198 = 2.2 nF'])
optB = cutoff(*variants['C182 = 1.2 nF, C184 = 3.3 nF, C198 = 3.3 nF (fitted)'])
fig, ax = plt.subplots(1, 2, figsize=(7.2, 3.0))
for a, d, ttl in ((ax[0], cur, 'C182 = 1.5 nF, C184 = 2.2 nF'), (ax[1], optB, 'C182 = 1.2 nF, C184 = 3.3 nF (fitted)')):
    a.hist(d['series_open'] * 1e9, bins=80, alpha=.6, color='#1f4e79', label='series opens')
    a.hist(d['shunt_close'] * 1e9, bins=80, alpha=.6, color='#a61e1e', label='shunt closes')
    a.set_title(ttl, fontsize=8); a.set_xlabel('Delay after Blanking falls (ns)', fontsize=8); a.legend(fontsize=7, frameon=False)
fig.tight_layout(); fig.savefig(FIG + 'sim_cutoff_mc.pdf'); plt.close(fig)

# ------------------------------------------------------------------ 2. fast thresholds
ref = 2.5 * U(.998, 1.002)
def thr_hi(vdac):
    r109, r15, r110 = res(1780, .001), res(2000, .001), res(30100, .001)
    g = 1 / r109 + 1 / r15 + 1 / r110
    return (ref / r109 + vdac / r15) / g
def thr_lo(vdac):
    r111, r16, r112 = res(30100, .001), res(2000, .001), res(1780, .001)
    g = 1 / r111 + 1 / r16 + 1 / r112
    return (ref / r111 + vdac / r16) / g
bias = ref * (res(1e4, .001)) / (res(1e4, .001) + res(1e4, .001))
dac_err = U(-.0025, .0025); off = U(-.0095, .0095)
fast = {}
# J1: sensitive gain 1 + 2.00k/1k = 3 (law 0.240 V/sqrt(W)); J2: 1 + 9.09k/1k = 10.1 (law 0.805 V/sqrt(W))
for name, a, rf in (('100 W (J1, normal range)', .080 * math.sqrt(100), None), ('15 W (J1, sensitive range)', .240 * math.sqrt(15), 2000),
                    ('10 W (J1, sensitive range)', .240 * math.sqrt(10), 2000), ('1 W (J1, sensitive range)', .240 * 1.0, 2000),
                    ('0.1 W (J2, sensitive range)', .805 * math.sqrt(.1), 9090)):
    vpk = a   # amplitude seen by the comparator for that power (profile law)
    vdac_nom = (1.25 + vpk - 1.2826) / 0.4566
    vdac = vdac_nom + dac_err
    t = thr_hi(vdac) + off
    gain_err = (1 + res(rf, .001) / res(1000, .001)) / (1 + rf / 1000) if rf else 1.0
    trip_amp = (t - bias) / gain_err                 # amplitude at which the comparator trips
    dv = trip_amp - vpk
    rel_p = 2 * dv / vpk                              # P ~ V^2
    fast[name] = dict(vpk_V=vpk, dac_V=float(vdac_nom), dv_mV=stats(dv * 1e3), dP_percent=stats(rel_p * 100))
R_['fast'] = fast
# RF-activity window
rv = U(.9, 1.1) * 1000 * U(.0, 1.0)      # RV1 setting 0..100 %, 10 % pot tolerance
rv1 = rv; r78 = res(1000, .01)
x = rv1 * r78 / (rv1 + r78 + 1e-9)
tot = res(4990, .001) + res(237, .01) + x + res(4990, .001)
i = ref / tot
half = (ref - res(4990, .001) * i) - bias
R_['detect_window_mV'] = stats(half * 1e3)
# noise margin: need half-window > offset + 5 sigma noise (268 uV RMS in sensitive range)
R_['detect_false_P'] = float(np.mean(half < (0.006 + 5 * 268e-6)))

# ------------------------------------------------------------------ 3. supervisors vs rails
def rail_and_thr():
    out = {}
    # 5 V rail
    vfb = U(1.228, 1.252); v5 = vfb * (1 + res(30900, .001) / res(10200, .001))
    r146, r147 = res(487, .01), res(1000, .01); r148, r149 = res(536, .01), res(1000, .01)
    uv = 3.23 * U(.991, 1.009) * (r146 + r147) / r147
    ov = 3.37 * U(.991, 1.009) * (r148 + r149) / r149
    u18 = 0.405 * U(.98, 1.02) * (res(100e3, .001) + res(10e3, .001)) / res(10e3, .001)
    efov = U(1.17, 1.22) * (res(34e3, .01) + res(10e3, .001)) / res(10e3, .001)
    out['+5 V'] = dict(rail=v5, thr={'UV (U63)': uv, 'OV (U64)': ov, 'U18 trip': u18, 'eFuse OVLO': efov}, lo=['UV (U63)', 'U18 trip'], hi=['OV (U64)', 'eFuse OVLO'])
    # 3.3 V rail
    v33 = 3.3 * U(.98, 1.02)
    u44 = 0.405 * U(.98, 1.02) * (res(63.4e3, .01) + res(10e3, .001)) / res(10e3, .001)
    efov3 = U(1.17, 1.22) * (res(20.5e3, .01) + res(10e3, .001)) / res(10e3, .001)
    out['+3.3 V'] = dict(rail=v33, thr={'U44 trip': u44, 'eFuse OVLO': efov3}, lo=['U44 trip'], hi=['eFuse OVLO'])
    # 2.5 V reference
    u45 = 0.405 * U(.98, 1.02) * (res(48.7e3, .01) + res(10e3, .001)) / res(10e3, .001)
    out['2.5 V ref'] = dict(rail=ref, thr={'U45 trip': u45}, lo=['U45 trip'], hi=[])
    # 6.5 V rail
    v65 = 6.5 * U(.97, 1.03)
    efov65 = U(1.17, 1.22) * (res(49.9e3, .01) + res(10e3, .001)) / res(10e3, .001)
    out['+6.5 V'] = dict(rail=v65, thr={'eFuse OVLO': efov65}, lo=[], hi=['eFuse OVLO'])
    # 12 V window
    v12 = 12 * U(.97, 1.03)
    uv12 = 0.4 * U(.99, 1.01) * (res(237e3, .01) + res(10e3, .001)) / res(10e3, .001)
    ov12 = 0.4 * U(.99, 1.01) * (res(348e3, .01) + res(10e3, .001)) / res(10e3, .001)
    out['+12 V'] = dict(rail=v12, thr={'UV (U65)': uv12, 'OV (U65)': ov12}, lo=['UV (U65)'], hi=['OV (U65)'])
    return out
sup = rail_and_thr()
R_['supervisors'] = {}
for k, d in sup.items():
    e = dict(rail=stats(d['rail']))
    for tn, tv in d['thr'].items():
        e[tn] = stats(tv)
        if tn in d['lo']:
            e[tn]['P_false_trip'] = float(np.mean(tv > d['rail']))       # rail nominal-population below the UV threshold
            e[tn]['margin_min_V'] = float(np.min(d['rail'] - tv))
        else:
            e[tn]['P_false_trip'] = float(np.mean(tv < d['rail']))
            e[tn]['margin_min_V'] = float(np.min(tv - d['rail']))
    R_['supervisors'][k] = e

# ------------------------------------------------------------------ 4. rail monitor (MCU ADC)
mon = {}
for name, rh, rl, tr_h, tr_l, lo, hi, nom in (('+12 V', 47e3, 10e3, .01, .01, 9.0, 14.5, 12), ('+6.5 V', 22e3, 10e3, .01, .01, 6.0, 7.0, 6.5),
                                               ('+5 V', 10e3, 10e3, .01, .01, 4.75, 5.25, 5.0), ('+3.3 V', 10e3, 10e3, .01, .01, 3.0, 3.55, 3.3)):
    k_nom = rl / (rh + rl)
    k = res(rl, tr_l) / (res(rh, tr_h) + res(rl, tr_l))
    err = (k_nom / k - 1) * 100 + U(-.5, .5) + (U(-1, 1) * 3.3 / 4096 / (k_nom * nom) * 100)
    read = nom * (1 + err / 100 * -1)  # measured value = pin / k_nom
    _SPREAD = {'+12 V': (.97, 1.03), '+6.5 V': (.97, 1.03), '+5 V': (4.941 / 5, 5.052 / 5), '+3.3 V': (.98, 1.02)}[name]
    true = nom * U(*_SPREAD)
    read = true * k / k_nom * (1 + U(-.005, .005)) + U(-1, 1) * 3.3 / 4096 / k_nom
    mon[name] = dict(err_percent=stats((read / true - 1) * 100), margin_lo=float(np.min(read - lo)), margin_hi=float(np.min(hi - read)), P_false=float(np.mean((read < lo) | (read > hi))),
                     worst_pin_V_at_hi=float(hi * k_nom * 1.0))
R_['rail_monitor'] = mon

# ------------------------------------------------------------------ 5. time constants
tc = {}
r124 = res(22e3, .001); c126 = cap(1e-6, 'X7R16'); tc['ARM debounce R124 C126 (ms)'] = stats(r124 * c126 * 1e3)
r185 = res(47e3, .01); c189 = cap(4.7e-9, 'X7R'); tc['TRX_CUT_OK filter R185 C189 (us)'] = stats(r185 * c189 * 1e6)
_FITK = 'C182 = 1.2 nF, C184 = 3.3 nF, C198 = 3.3 nF (fitted)'
tc['TRX_CUT_OK filter vs longest cut-off (ratio)'] = stats(r185 * c189 / (R_['cutoff_corners'][_FITK]['shunt_close_max'] * 1e-9))
tc['RF input high-pass corner (Hz)'] = stats(1 / (2 * math.pi * (res(2490, .01) + res(10e3, .001)) * cap(100e-9, 'X7R')))
tc['Threshold filter 1 nF with R15||R109||R110 (us)'] = stats(cap(1e-9, 'C0G') * 910 * 1e6)
tc['J18 loop filter R163 C163 (ms)'] = stats(res(10e3, .01) * cap(100e-9, 'X7R') * 1e3)
R_['time_constants'] = tc

# ------------------------------------------------------------------ 6. currents and LEDs
cur_ = {}
v33 = 3.3 * U(.95, 1.05); vf = U(1.0, 1.4)
cur_['U106 LED via R194 (mA)'] = stats((v33 - vf) / res(270, .01) * 1e3)
v5 = 5 * U(.95, 1.05)
cur_['U4 LED via R216 = 301 ohm, +5 V from 4.75 to 5.25 V, VF up to 1.5 V (mA)'] = stats((U(4.75, 5.25) - U(1.0, 1.5)) / res(301, .01) * 1e3)
cur_['TR input LED via R190 at 5 V (mA)'] = stats((5 * U(.95, 1.05) - U(1.0, 1.4)) / res(470, .01) * 1e3)
cur_['TR input LED via R190 at TTL minimum 2.4 V (mA)'] = stats((2.4 - U(1.0, 1.4)) / res(470, .01) * 1e3)
for led, vfl in (('green/red/yellow', (1.8, 2.3)), ('blue', (2.8, 3.4))):
    cur_['LED %s (mA)' % led] = stats((v5 - U(*vfl) - 0.1) / res(470, .01) * 1e3)
R_['currents'] = cur_
# eFuse limits
ef = {}
for n_, r_, tol in (('U83 +6.5 V', 2050, .01), ('U84 +5 V', 1820, .01), ('U85 +3.3 V', 3830, .01)):
    ef[n_] = stats((903 / res(r_, tol) + .0112) * U(.91, 1.09))
R_['efuse_limits_A'] = ef

# ------------------------------------------------------------------ 7. watchdog
wd = dict(window_ms=(2.22, 9.35), period_ms=4.0, margin_early_ms=4.0 * .99 - 2.22, margin_late_ms=9.35 - 4.0 * 1.01)
R_['watchdog'] = wd

# ------------------------------------------------------------------ 8. fault injection on the decision chain
def chain(PWR5=1, SUP=1, WD=1, G1=1, G2=1, TRX=1, OV=1, CFG=1, busy=0, ack=0, armed_prev=0, out=1):
    allok = PWR5 and SUP and WD and G1 and G2 and TRX and OV and CFG
    clear = 1 if allok else 0
    armed = 0 if not clear else (1 if (ack and not busy) else armed_prev)
    blank = int(bool(armed and out and WD and clear))
    return clear, armed, blank
faults = []
base = dict()
c, a, b = chain(ack=1)
faults.append(('Reference (all good, ARM pressed)', c, a, b))
for key, label in (('PWR5', 'STOP bus low / 5 V fault (PWR5_OK)'), ('SUP', 'HW_SUPPLY_OK low (3.3 V or 2.5 V)'), ('WD', 'Watchdog expired'),
                   ('G1', 'Range J1 mismatch'), ('G2', 'Range J2 mismatch'), ('TRX', 'Cut-off state check failed'), ('OV', 'Comparator tripped'), ('CFG', 'CONFIG not valid')):
    c, a, b = chain(armed_prev=1, **{key: 0})
    faults.append((label, c, a, b))
c, a, b = chain(armed_prev=1, out=0); faults.append(('MCU withdraws Out', c, a, b))
c, a, b = chain(ack=1, busy=1); faults.append(('ARM pressed while RF present / Out high (busy), not armed before', c, a, b))
c, a, b = chain(ack=1, armed_prev=0, PWR5=0); faults.append(('ARM pressed during a fault', c, a, b))
R_['faults'] = [dict(case=f[0], CLEAR_N=f[1], ARMED=f[2], Blanking=f[3]) for f in faults]
# exhaustive check: Blanking=1 only if all conditions are good and armed
bad = 0
import itertools
for bits in itertools.product([0, 1], repeat=11):
    PWR5, SUP, WD, G1, G2, TRX, OV, CFG, busy, ack, prev = bits
    for out in (0, 1):
        c, a, b = chain(PWR5, SUP, WD, G1, G2, TRX, OV, CFG, busy, ack, prev, out)
        if b and not (PWR5 and SUP and WD and G1 and G2 and TRX and OV and CFG and out and a):
            bad += 1
R_['exhaustive_cases'] = 2 ** 12
R_['exhaustive_violations'] = bad

json.dump(R_, open(OUT + 'results.json', 'w'), indent=1)
print('done')
for k, v in cut.items():
    print(k, 'series open mean %.0f ns, shunt close mean %.0f ns, P(overlap)=%.4f, P(gap<150ns)=%.4f, resume viol=%.4f, dummy not last=%.4f' % (
        v['series_open']['mean'], v['shunt_close']['mean'], v['P_overlap_cut'], v['P_gap_below_150ns'], v['P_resume_order_violation'], v['P_dummy_not_last']))
for k, v in fast.items():
    print(k, 'dV mV 0.1-99.9 %%: %.1f..%.1f ; dP %% %.1f..%.1f' % (v['dv_mV']['p001'], v['dv_mV']['p999'], v['dP_percent']['p001'], v['dP_percent']['p999']))
print('detect window mV', {k: round(v, 1) for k, v in R_['detect_window_mV'].items() if v is not None}, 'false P', R_['detect_false_P'])
for k, v in R_['supervisors'].items():
    print(k, {tn: (round(tv['min'], 3), round(tv['max'], 3), tv['P_false_trip']) for tn, tv in v.items() if tn != 'rail'}, 'rail', round(v['rail']['min'], 3), round(v['rail']['max'], 3))
for k, v in mon.items():
    print('monitor', k, round(v['err_percent']['p001'], 2), round(v['err_percent']['p999'], 2), v['P_false'])
for k, v in tc.items():
    print(k, round(v['min'], 3), round(v['max'], 3))
for k, v in cur_.items():
    print(k, round(v['min'], 2), round(v['max'], 2))
print(ef.keys(), {k: (round(v['min'], 3), round(v['max'], 3)) for k, v in ef.items()})
print('exhaustive', R_['exhaustive_cases'], 'violations', bad)
