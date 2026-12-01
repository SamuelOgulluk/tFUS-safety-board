p = 'hardware/simulation/simulations_20261124/run_tolerances.py'
t = open(p, encoding='utf8').read()
reps = [
    ("variants = {'Before (C182 1.5 nF, C184 2.2 nF)': (1.5e-9, 2.2e-9, 2.2e-9),\n            'Now (C182 1.0 nF, C184 2.2 nF)': (1.0e-9, 2.2e-9, 2.2e-9),\n            'Alternative (C182 1.5 nF, C184 4.7 nF)': (1.5e-9, 4.7e-9, 2.2e-9),\n            'Alternative (C182 1.0 nF, C184 3.3 nF)': (1.0e-9, 3.3e-9, 2.2e-9)}",
     "variants = {'C182 = 1.5 nF, C184 = 2.2 nF': (1.5e-9, 2.2e-9, 2.2e-9),\n            'C182 = 1.0 nF, C184 = 2.2 nF (fitted)': (1.0e-9, 2.2e-9, 2.2e-9),\n            'C182 = 1.5 nF, C184 = 4.7 nF': (1.5e-9, 4.7e-9, 2.2e-9),\n            'C182 = 1.0 nF, C184 = 3.3 nF': (1.0e-9, 3.3e-9, 2.2e-9)}"),
    ("cur = cutoff(*variants['Before (C182 1.5 nF, C184 2.2 nF)'])\noptB = cutoff(*variants['Now (C182 1.0 nF, C184 2.2 nF)'])",
     "cur = cutoff(*variants['C182 = 1.5 nF, C184 = 2.2 nF'])\noptB = cutoff(*variants['C182 = 1.0 nF, C184 = 2.2 nF (fitted)'])"),
    ("(ax[0], cur, 'Before: C182 = 1.5 nF'), (ax[1], optB, 'Now: C182 = 1.0 nF')", "(ax[0], cur, 'C182 = 1.5 nF'), (ax[1], optB, 'C182 = 1.0 nF (fitted)')"),
    ("off = U(-.0065, .0065)", "off = U(-.0095, .0095)"),
    ('"TLV3502 input offset +-6.5 mV max and 6 mV hysteresis (datasheet); DAC80504 total unadjusted error +-0.1 % FSR max (+-2.5 mV, datasheet).",',
     '"TLV3502 input offset +-6.5 mV max and 6 mV hysteresis (datasheet; +-3 mV added to the offset budget, total +-9.5 mV); DAC80504 total unadjusted error +-0.1 % FSR max (+-2.5 mV, datasheet).",'),
    ("cur_['U4 LED via R216 (mA)'] = stats((v5 - U(1.0, 1.4)) / res(330, .01) * 1e3)",
     "cur_['U4 LED via R216 = 301 ohm, +5 V from 4.75 to 5.25 V, VF up to 1.5 V (mA)'] = stats((U(4.75, 5.25) - U(1.0, 1.5)) / res(301, .01) * 1e3)"),
]
for a, b in reps:
    if a not in t:
        print('NOT FOUND', a[:60])
    t = t.replace(a, b)
corner = '''
# ---- deterministic corners of the cut-off timing (all extremes together)
import itertools


def corners(C182, C184, C198):
    out = dict(gap_cut=1e9, gap_resume=1e9, gap_dummy=1e9, series_open_max=0, series_open_min=1e9, shunt_close_max=0, shunt_close_min=1e9)
    for r183, c182, r184, c184, r189, c198, vdd, vtp_hi, vtn_hi, vtp2_hi, ds, dh, dd, fd in itertools.product((.99, 1.01), (.95, 1.05), (.99, 1.01), (.95, 1.05), (.99, 1.01), (.95, 1.05), (3.135, 3.465), (0, 1), (0, 1), (0, 1), (60e-9, 130e-9), (60e-9, 130e-9), (60e-9, 130e-9), (40e-9, 140e-9)):
        f = (vdd - 3.0) / 1.5
        vtp = (1.48 + f * (2.19 - 1.48)) + vtp_hi * ((1.92 + f * (2.74 - 1.92)) - (1.48 + f * (2.19 - 1.48)))
        vtn = (0.89 + f * (1.51 - 0.89)) + vtn_hi * ((1.20 + f * (1.97 - 1.20)) - (0.89 + f * (1.51 - 0.89)))
        vtp2 = (1.50 + f * (2.16 - 1.50)) + vtp2_hi * ((1.87 + f * (2.74 - 1.87)) - (1.50 + f * (2.16 - 1.50)))
        t_so = 1e3 * r183 * C182 * c182 * math.log(vdd / vtn) + ds
        t_sc = 1e3 * r184 * C184 * c184 * math.log(vdd / (vdd - vtp)) + dh
        t_so2 = fd + dh
        t_sc2 = 1e3 * r183 * C182 * c182 * math.log(vdd / (vdd - vtp)) + ds
        t_do2 = 1e3 * r189 * C198 * c198 * math.log(vdd / (vdd - vtp2)) + dd
        out['gap_cut'] = min(out['gap_cut'], t_sc - t_so)
        out['gap_resume'] = min(out['gap_resume'], t_sc2 - t_so2)
        out['gap_dummy'] = min(out['gap_dummy'], t_do2 - t_sc2)
        out['series_open_max'] = max(out['series_open_max'], t_so); out['series_open_min'] = min(out['series_open_min'], t_so)
        out['shunt_close_max'] = max(out['shunt_close_max'], t_sc); out['shunt_close_min'] = min(out['shunt_close_min'], t_sc)
    return {k: v * 1e9 for k, v in out.items()}


R_['cutoff_corners'] = {k: corners(*v) for k, v in variants.items()}
'''
t = t.replace("R_['cutoff'] = cut\n", "R_['cutoff'] = cut\nimport math\n" + corner, 1)
open(p, 'w', encoding='utf8').write(t)
print('ok')
