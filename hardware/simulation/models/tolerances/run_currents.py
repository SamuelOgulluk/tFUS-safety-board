"""Supply current of each rail, Monte-Carlo over component supply currents and converter losses.

Not a SPICE transient: a DC budget of every load of the netlist, in two states:
  idle     : powered, ready, not armed, no RF (series switch open, shunt and dummy load closed)
  emission : armed, authorised, RF present, amplifier contactor requested
Each value is (minimum, typical, maximum) in mA, drawn from a triangular distribution.
'source' says where it comes from: DS = datasheet value read, NET = computed from the netlist resistors,
EST = engineering assumption (datasheet value not read or not given).
Output: results/tolerances_20261124/currents.json. Inrush and start-up are NOT covered.
"""
import json, os
import numpy as np

rng = np.random.default_rng(1)
N = 200000
HERE = os.path.dirname(os.path.abspath(__file__))


def T(lo, typ, hi):
    return (lo, typ, hi)


# ---------------- loads, mA : (name, rail, idle, emission, source)
L = []


def load(name, rail, idle, emit=None, src='DS'):
    L.append((name, rail, idle, idle if emit is None else emit, src))


def res(v, ohms):
    i = 1000.0 * v / ohms
    return T(0.99 * i, i, 1.01 * i)


# +5V
load('ADL5511 x2 (U8, U9)', '5V', T(37, 43, 49), T(50, 66, 87.6), 'DS typ 21.5 mA, 43.8 mA at +15 dBm; spread EST')
load('OPA810 x2 (U12, U32)', '5V', T(6.3, 7.4, 9.0))
load('TLV3502 x3, two comparators each (U13, U14, U33)', '5V', T(15, 19.2, 30), src='DS 3.2 typ / 5 max per comparator; min EST')
load('DAC80504 analog supply (U17)', '5V', T(2.3, 2.8, 3.6))
load('AHCT gates, inputs driven at 3.3 V (U27, U66, U107)', '5V', T(0.1, 3, 10), src='EST')
load('References, analog switch (U30, U38, U77)', '5V', T(0.05, 0.1, 0.2), src='EST')
load('Dividers R19/R20, R48/R49, R146-R149, R202/R203', '5V', res(1, 1 / (5 / 110e3 + 5 / 20e3 + 5 / 1487 + 5 / 1536 + 5 / 20e3)), src='NET')
load('Status LEDs (idle: green; emission: green, yellow, blue)', '5V', T(5, 6, 7), T(13, 16, 19), 'NET')
load('PhotoMOS U4 LED (while armed)', '5V', T(0, 0, 0), T(10.7, 12.7, 14.2), 'NET')
load('Nucleo E5V (powered by USB, jumper on U5V)', '5V', T(0, 0, 0), src='NET')

# +3.3V
load('Gate drivers, logic side, x3 (U86, U89, U99)', '3V3', T(2.4, 3.0, 3.9), src='DS 1.0 typ / 1.3 max; min EST')
load('MCP3208 (U28)', '3V3', T(0.2, 0.32, 0.4))
load('MCP6004 (U29)', '3V3', T(0.24, 0.4, 0.68), src='EST')
load('Supervisors and watchdog (7 parts)', '3V3', T(0.03, 0.08, 0.2), src='EST')
load('Timer LTC6993, DAC interface', '3V3', T(0.05, 0.1, 0.2), src='EST')
load('CMOS logic, static and switching', '3V3', T(0.05, 0.2, 1.0), T(0.2, 1.5, 5.0), 'EST')
load('Dividers R50/R51, R83/R84, R204/R205 and e-stop loop R162/R163', '3V3', T(0.66, 0.675, 0.69), src='NET')
load('Pull-ups held low (gate feedback, TR)', '3V3', T(0.3, 0.33, 0.35), T(0.3, 0.33, 1.9), 'NET')
load('PhotoMOS U106 LED (contactor requested)', '3V3', T(0, 0, 0), T(7.2, 7.8, 8.4), 'NET')

# ---------------- isolated converters (load on +5V)
# MEJ1S0512SC (1 W): input power read on the efficiency-against-load curve of the MEJ1 datasheet (5 V input):
#   about 28 % at 10 % load and 74 % at full load, i.e. Pin = P0 + 1.10 x Pout with P0 = 0.25 W.
# No no-load input current is given: P0 is the dominant uncertainty.
P0 = T(0.18, 0.25, 0.33)          # W per converter, EST from the curve
KP = T(1.05, 1.10, 1.18)
VISO = T(11.4, 12.3, 13.0)          # with the minimum load below the converter stays at 10 % load or more
RMIN = T(1287, 1300, 1313)          # R195, R196, R197: minimum load on each isolated output, ohm (NET, 1 %)
IVH = T(1.0, 1.3, 1.8)            # STGAP2S isolated side, mA (DS 1.3 typ / 1.8 max)
ILED = 4.9                        # feedback LED while the gate is high, mA (NET, R177/R181 2.2 k)
IPD = 1.2                         # gate pull-down while the gate is high, mA (NET, 10 k)
GATES = {'idle': {'series': 0, 'shunt': 1, 'dummy': 1}, 'emission': {'series': 1, 'shunt': 0, 'dummy': 0}}


def draw(t, typical):
    lo, typ, hi = t
    if typical or hi == lo:
        return np.full(N, typ, float)
    return rng.triangular(lo, typ, hi, N)


def simulate(state, typical=False):
    rails = {'5V': np.zeros(N), '3V3': np.zeros(N)}
    for name, rail, idle, emit, src in L:
        rails[rail] = rails[rail] + draw(idle if state == 'idle' else emit, typical)
    p0, kp, viso = draw(P0, typical), draw(KP, typical), draw(VISO, typical)   # same part, same curve: correlated
    conv = np.zeros(N)
    for sw, high in GATES[state].items():
        iout = draw(IVH, typical) + (IPD + (ILED if sw != 'dummy' else 0)) * high + 1000 * viso / draw(RMIN, typical)
        pin = p0 + kp * viso * iout / 1000
        conv = conv + 1000 * pin / 5.0
    i5 = rails['5V'] + conv
    i33 = rails['3V3']
    iq = lambda: draw(T(0.15, 0.193, 0.259), typical)                        # eFuse quiescent (DS)
    i5raw = i5 + iq() + draw(T(0.23, 0.235, 0.24), typical)                    # + U84 and its dividers
    i33raw = i33 + iq() + draw(T(0.10, 0.108, 0.11), typical)
    i65 = i5raw + draw(T(0.2, 1.0, 3.0), typical) + i33raw + draw(T(0.1, 0.5, 1.5), typical) + 0.203   # + LDO ground currents (EST)
    iu80 = i65 + iq() + 0.108
    eff = draw(T(0.88, 0.91, 0.94), typical)                                    # U80 at 12 V input (EST, DS 95 % at minimum input)
    i12 = 6.5 * iu80 / (eff * 12.0) + 0.30
    return {'+12 V input': i12, '+6.5 V rail': i65, 'U80 output': iu80, '+5 V rail': i5, '+3.3 V rail': i33, 'converters': conv}


LIMITS = {'+6.5 V rail': 'U83 +6.5 V', '+5 V rail': 'U84 +5 V', '+3.3 V rail': 'U85 +3.3 V'}
RES = os.path.join(HERE, '..', '..', 'results', 'tolerances_20261124')
R = json.load(open(os.path.join(RES, 'results.json')))
out = {'rails': {}, 'loads': [{'name': n, 'rail': r, 'idle_mA': i, 'emission_mA': e, 'source': s} for n, r, i, e, s in L]}
for state in ('idle', 'emission'):
    mc = simulate(state)
    nom = simulate(state, True)
    for k, v in mc.items():
        d = out['rails'].setdefault(k, {})
        d[state] = dict(nom=float(nom[k][0]) / 1000, p001=float(np.percentile(v, 0.1)) / 1000, p999=float(np.percentile(v, 99.9)) / 1000)
        if k in LIMITS:
            lim = R['efuse_limits_A'][LIMITS[k]]
            ilim = rng.normal(lim['mean'], lim['sd'], N).clip(lim['min'], lim['max']) * 1000
            d[state]['P_over_limit'] = float(np.mean(v > ilim))
        if k == 'U80 output':
            d[state]['P_over_rating'] = float(np.mean(v > 1000))
json.dump(out, open(os.path.join(RES, 'currents.json'), 'w'), indent=1)
for k, d in out['rails'].items():
    for s, x in d.items():
        extra = ''.join('  %s=%.1f%%' % (a, 100 * x[a]) for a in ('P_over_limit', 'P_over_rating') if a in x)
        print('%-13s %-8s nom %.3f A  [%.3f - %.3f]%s' % (k, s, x['nom'], x['p001'], x['p999'], extra))
