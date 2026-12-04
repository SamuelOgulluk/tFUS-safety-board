"""Drive of the Blanking line: U75 (SN74HC21) modelled as a source with an output resistance.

U75 charges C182 (through R183) and C198 (through R189, D12 on the falling edge). U92 inverts Blanking and drives
R184 / C184. 20 000 random boards, time step 0.5 ns. D12 (BAT54) is fitted to the datasheet maximum forward voltages.
Output: results/tolerances_20261124/blanking_drive.json (delays in ns after the Blanking edge, currents in mA).
"""
import json
import os
import numpy as np

N = 20000
rng = np.random.default_rng(1)


def U(a, b):
    return rng.uniform(a, b, N)


def run(ro_lo, ro_hi):
    vdd = 3.3 * U(.95, 1.05)
    ro = U(ro_lo, ro_hi)
    r183, r184, r189 = (1e3 * U(.99, 1.01) for _ in range(3))
    r38 = 10e3 * U(.99, 1.01)
    c182 = 1.2e-9 * U(.95, 1.05)
    c184 = 3.3e-9 * U(.95, 1.05)
    c198 = 3.3e-9 * U(.95, 1.05)
    f = (vdd - 3.0) / 1.5

    def thr(a3, b3, a45, b45):
        lo = a3 + f * (a45 - a3)
        hi = b3 + f * (b45 - b3)
        return lo + U(0, 1) * (hi - lo)

    vtp = thr(1.48, 1.92, 2.19, 2.74)
    vtn = thr(0.89, 1.20, 1.51, 1.97)
    vtp2 = thr(1.50, 1.87, 2.16, 2.74)
    vtn2 = thr(0.89, 1.20, 1.51, 1.97)
    vtn92, vtp92 = thr(0.89, 1.20, 1.51, 1.97), thr(1.50, 1.87, 2.16, 2.74)
    v27 = U(0.8, 2.0)  # AHCT input threshold (VIL to VIH)
    d_s, d_h, d_d = U(60, 130), U(60, 130), U(60, 130)
    # BAT54 fit: 0.24 V at 0.1 mA, 0.32 V at 1 mA, 0.41 V at 10 mA, about 0.55 V at 40 mA
    nvt, Is, rs = 0.034, 1.0e-7, 3.0
    res = {}
    for edge in ('fall', 'rise'):
        high = edge == 'rise'
        v182 = np.zeros(N) if high else vdd.copy()
        v198 = np.zeros(N) if high else vdd.copy()
        v184 = vdd.copy() if high else np.zeros(N)
        vb = np.zeros(N) if high else vdd.copy()
        vs = vdd if high else 0 * vdd
        u92 = vdd.copy() if not high else np.zeros(N)
        u92 = np.zeros(N) if not high else vdd.copy()
        t = {k: np.full(N, np.nan) for k in ('u27', 'dum', 'ser', 'shu')}
        imax = np.zeros(N)
        dt = 0.5e-9
        vd = np.zeros(N)
        for i in range(14000):
            # solve the Blanking node (Newton on the diode DUM_N -> Blanking)
            for _ in range(60 if i < 4 else 4):
                x = np.clip((v198 - vb - vd) / nvt, -40, 0) if False else None
                dv = v198 - vb
                # diode current for the voltage dv (iterate junction voltage with series resistance)
                idi = np.where(dv > 0, Is * np.expm1(np.clip(vd / nvt, -40, 30)), 0.0)
                g = Is / nvt * np.exp(np.clip(vd / nvt, -40, 30))
                err = vd + idi * rs - dv
                vd = np.where(dv > 0, vd - np.clip(err / (1 + g * rs), -0.05, 0.05), 0.0)
                idi = np.where(dv > 0, Is * np.expm1(np.clip(vd / nvt, -40, 30)), 0.0)
                gd = np.where(dv > 0, g / (1 + g * rs), 0.0)
                f_ = (vs - vb) / ro + (v182 - vb) / r183 + (v198 - vb) / r189 + idi - vb / r38
                df = -(1 / ro + 1 / r183 + 1 / r189 + 1 / r38) - gd
                vb = vb - np.clip(f_ / df, -0.2, 0.2)
            idi = np.where(v198 > vb, Is * np.expm1(np.clip(vd / nvt, -40, 30)), 0.0)
            imax = np.maximum(imax, np.abs((vs - vb) / ro))
            v182 -= (v182 - vb) / r183 / c182 * dt
            v198 -= ((v198 - vb) / r189 + idi) / c198 * dt
            now = i * dt * 1e9
            # U92 inverter on Blanking drives R184/C184
            if not high:
                u92 = np.where(vb < vtn92, vdd, u92)
            else:
                u92 = np.where(vb > vtp92, 0.0, u92)
            v184 += (u92 - v184) / r184 / c184 * dt   # D6 fast path handled below
            if high:
                v184 = np.where(u92 == 0, v184 - np.maximum(v184 - 0.4, 0) / 30 / c184 * dt, v184)

            def mark(k, cond, extra):
                m = cond & np.isnan(t[k])
                t[k][m] = now + extra[m] if np.ndim(extra) else now + extra
            if not high:
                mark('u27', vb < v27, 0 * vdd)
                mark('dum', v198 < vtn2, d_d)
                mark('ser', v182 < vtn, d_s)
                mark('shu', v184 > vtp, d_h)
            else:
                mark('u27', vb > v27, 0 * vdd)
                mark('dum', v198 > vtp2, d_d)
                mark('ser', v182 > vtp, d_s)
                mark('shu', v184 < vtn, d_h)
        res[edge] = (t, imax)
    return res


OUT = {}
for name, lo, hi in (('typical', 45, 80), ('worst', 70, 200)):
    r = run(lo, hi)
    tf, i_f = r['fall']
    tr, i_r = r['rise']
    for k in tf:
        print(name, 'fall', k, round(np.nanmin(tf[k])), round(np.nanmax(tf[k])), int(np.isnan(tf[k]).sum()))
    for k in tr:
        print(name, 'rise', k, round(np.nanmin(tr[k])), round(np.nanmax(tr[k])), int(np.isnan(tr[k]).sum()))
    g = tf['shu'] - tf['ser']
    print(name, 'margin cut', round(g.min()), 'resume', round((tr['ser'] - tr['shu']).min()), 'dummy last', round((tr['dum'] - tr['ser']).min()))
    print(name, 'U75 peak mA fall', round(i_f.min() * 1e3), round(i_f.max() * 1e3), 'rise', round(i_r.min() * 1e3), round(i_r.max() * 1e3), flush=True)
    d = {}
    for edge, t in (('fall', tf), ('rise', tr)):
        for k, v in t.items():
            d['%s_%s' % (edge, k)] = [float(np.min(v)), float(np.max(v))]
    d['margin_cut_min'] = float(g.min())
    d['margin_resume_min'] = float((tr['ser'] - tr['shu']).min())
    d['margin_dummy_last_min'] = float((tr['dum'] - tr['ser']).min())
    d['u75_peak_mA'] = [float(i_f.min() * 1e3), float(i_f.max() * 1e3)]
    OUT[name] = d
here = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(here, '..', '..', 'results', 'tolerances_20261124', 'blanking_drive.json'), 'w') as fh:
    json.dump(OUT, fh, indent=1)
