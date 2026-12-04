"""Cut-off campaign from 200 kHz to 1 MHz (LTspice), built from the HT model of hardware/simulation/ltspice/stress_20261113/ht.net.

Differences with the earlier campaign: the timing capacitors are the fitted ones (C182 1.2 nF, C184 3.3 nF, C198 3.3 nF), the isolated gate
supplies are 12 V (11.4 and 14 V as corners), and the transducer network is re-scaled in frequency (every L and C divided by f/517 kHz,
resistances unchanged) so that the load is the same matched transducer at each frequency. Run from the project root.
"""
import json, re, subprocess, sys
from pathlib import Path

ROOT = Path('.')
SRC = ROOT / 'hardware/simulation/ltspice/stress_20261113/ht.net'
OUT = ROOT / 'hardware/simulation/ltspice/frequency_campaign_20261130'
LT = __import__('os').path.expanduser('~/AppData/Local/Programs/ADI/LTspice/LTspice.exe')
OUT.mkdir(exist_ok=True)

CS, CH, CD = 1.2e-9, 3.3e-9, 3.3e-9
TOL = 0.08     # 5 % capacitors + 1 % resistors + margin
base = dict(f=517000.0, p=120, phase=0.0, cs=CS, ch=CH, cd=CD, c0=2e-9, rl=50, noise=0, stuck=0, delay=75e-9, vdr=12.0)
cases = []


def add(label, **kw):
    c = dict(base)
    c.update(kw)
    c['label'] = label
    cases.append(c)


for f in (517000.0, 200000.0, 400000.0, 800000.0, 1000000.0):
    for ph in (0, .25, .5, .75):
        add('nominal', f=f, phase=ph)
    if f == 517000.0:
        continue
    add('series late, shunt early', f=f, cs=CS * (1 + TOL), ch=CH * (1 - TOL), cd=CD * (1 - TOL))
    add('series early, shunt late', f=f, cs=CS * (1 - TOL), ch=CH * (1 + TOL), cd=CD * (1 + TOL), phase=.25)
    add('gate supply 11.4 V', f=f, vdr=11.4)
    add('gate supply 14 V', f=f, vdr=14.0)
    add('driver delay 50 ns', f=f, delay=50e-9)
    add('driver delay 90 ns', f=f, delay=90e-9, phase=.25)
    add('transducer C0 x0.5', f=f, c0=1e-9)
    add('transducer C0 x2', f=f, c0=4e-9)
    add('transducer shorted', f=f, rl=0.05)
    add('transducer open', f=f, rl=1e9)
    add('amplifier ignores GATE', f=f, stuck=1)

deck = SRC.read_text(encoding='ascii')
# frequency scaling of the transducer network
deck = deck.replace('Lser trx nl 1.58312e-05 Rser=0.1', 'Lser trx nl {1.58312e-05*517000/f} Rser=0.1')
deck = deck.replace('Csh nl 0 1.18305e-09', 'Csh nl 0 {1.18305e-09*517000/f}')
deck = deck.replace('C0 nl 0 {c0}', 'C0 nl 0 {c0*517000/f}')
deck = deck.replace('Lmot nm1 nm2 0.000253303', 'Lmot nm1 nm2 {0.000253303*517000/f}')
deck = deck.replace('Cmot nm2 0 4e-10', 'Cmot nm2 0 {4e-10*517000/f}')
assert deck.count('15*u(') == 3
deck = deck.replace('15*u(', '{vdr}*u(')
# parameters
i = deck.index('.step param k')
j = deck.index('BVDS1')
n = len(cases)
head = '.step param k 0 %d 1\n' % (n - 1)
for key in ('f', 'p', 'phase', 'cs', 'ch', 'cd', 'c0', 'rl', 'noise', 'stuck', 'delay', 'vdr'):
    head += '.param %s=table(k,%s)\n' % (key, ','.join('%d,%.12g' % (k, c[key]) for k, c in enumerate(cases)))
deck = deck[:i] + head + '\n' + deck[j:]
# the .tran must be defined before the .step, as in the original: keep order
net = OUT / 'coupure_freq.net'
net.write_text(deck, encoding='ascii')
(OUT / 'cases.json').write_text(json.dumps(cases, indent=1))
print(n, 'cases written')

if '--run' in sys.argv:
    r = subprocess.run([LT, '-b', str(net.resolve())], capture_output=True, text=True, timeout=7200)
    print('LTspice exit', r.returncode)

log = OUT / 'cutoff_freq.log'
if log.exists() and '--parse' in sys.argv:
    t = log.read_text(errors='replace')
    meas = {}
    for m in re.finditer(r'Measurement: (\w+)\n\s+step\t[^\n]*\n((?:\s+\d+\t[^\n]*\n)+)', t):
        meas[m.group(1)] = {int(l.split('\t')[0]): float(l.split('\t')[1]) for l in m.group(2).splitlines() if l.strip()}
    rows = []
    for k, c in enumerate(cases):
        row = dict(c)
        for key, v in meas.items():
            row[key] = v.get(k + 1)
        rows.append(row)
    (OUT / 'results.json').write_text(json.dumps(rows, indent=1))
    print(len(rows), 'rows parsed;', sorted(meas))
