"""Checks that the LTspice sheets in models/full_board/sheets connect exactly like the KiCad schematic.

Reads only the generated .asc and .asy files (wires, flags, symbol pins), rebuilds the nets, and compares them with the pin partition
of the KiCad netlist (models/full_board/source_netlist.xml or a fresh export).

    python hardware/tools/verify_ltspice_sheets.py [netlist.xml]
"""
import sys, re, collections
from pathlib import Path
import xml.etree.ElementTree as E

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / 'hardware/simulation/models/full_board/sheets'
XML = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'hardware/simulation/models/full_board/model/source_netlist.xml'

LT = {'R0': ((1, 0), (0, 1)), 'R90': ((0, -1), (1, 0)), 'R180': ((-1, 0), (0, -1)), 'R270': ((0, 1), (-1, 0)),
      'M0': ((-1, 0), (0, 1)), 'M90': ((0, 1), (1, 0)), 'M180': ((1, 0), (0, -1)), 'M270': ((0, -1), (-1, 0))}


def asy_pins(name, cache={}):
    if name in cache:
        return cache[name]
    pins = []
    cur = None
    for l in (D / (name + '.asy')).read_text(errors='replace').splitlines():
        if l.startswith('PIN '):
            _, x, y = l.split()[:3]
            cur = [int(x), int(y), None]
            pins.append(cur)
        elif l.startswith('PINATTR PinName') and cur is not None:
            cur[2] = l.split(None, 2)[2].split(':')[-1]
    cache[name] = pins
    return pins


class UF:
    def __init__(self):
        self.p = {}

    def f(self, a):
        self.p.setdefault(a, a)
        while self.p[a] != a:
            self.p[a] = self.p[self.p[a]]
            a = self.p[a]
        return a

    def u(self, a, b):
        self.p[self.f(a)] = self.f(b)


uf = UF()
pinpos = {}                 # (ref, pin) -> point key
nsym = 0
for asc in sorted(D.glob('*.asc')):
    sheet = asc.stem
    cur_sym = None
    for l in asc.read_text(errors='replace').splitlines():
        t = l.split()
        if not t:
            continue
        if t[0] == 'WIRE':
            a = (sheet, int(t[1]), int(t[2])); b = (sheet, int(t[3]), int(t[4]))
            uf.u(a, b)
        elif t[0] == 'FLAG':
            p = (sheet, int(t[1]), int(t[2]))
            uf.u(p, ('net', t[3].lower()))
        elif t[0] == 'SYMBOL':
            cur_sym = [t[1], int(t[2]), int(t[3]), t[4], None]
        elif t[0] == 'SYMATTR' and t[1] == 'InstName' and cur_sym is not None:
            cur_sym[4] = re.sub(r'_u\d+$', '', t[2])
            name, x, y, code, ref = cur_sym
            m = LT[code]
            for px, py, num in asy_pins(name):
                X = x + m[0][0] * px + m[0][1] * py
                Y = y + m[1][0] * px + m[1][1] * py
                pinpos[(ref, num)] = pinpos.get((ref, num), []) + [(sheet, X, Y)]
                nsym += 1
            cur_sym = None
# pins join the net of the point where they sit
for (ref, num), pts in pinpos.items():
    for p in pts:
        uf.f(p)
lt_net = {}
for (ref, num), pts in pinpos.items():
    lt_net[(ref, num)] = uf.f(pts[0])
# KiCad partition
root = E.parse(XML).getroot()
kc = collections.defaultdict(set)
kname = {}
for n in root.findall('./nets/net'):
    nm = n.get('name')
    for nd in n.findall('node'):
        kc[nm].add((nd.get('ref'), nd.get('pin')))
        kname[(nd.get('ref'), nd.get('pin'))] = nm
# pins of the KiCad netlist are named by pin number; asy PinName keeps the number after ':'
bad = 0
lt_groups = collections.defaultdict(set)
for pin, g in lt_net.items():
    lt_groups[g].add(pin)
# compare: each KiCad net with >1 pins must be exactly one LTspice group (restricted to pins that exist in the sheets)
missing_pins = [p for p in kname if p not in lt_net and not p[0].startswith('#')]
print('pins in KiCad netlist:', len(kname), 'pins drawn on sheets:', len(lt_net), 'not drawn:', len(missing_pins))
mism = 0
shown = 0
for nm, pins in kc.items():
    pins = {p for p in pins if p in lt_net}
    if len(pins) < 2:
        continue
    groups = {lt_net[p] for p in pins}
    if len(groups) > 1:
        mism += 1
        if shown < 12:
            shown += 1
            print('SPLIT   ', nm, 'pins', len(pins), 'groups', len(groups), sorted(pins)[:6])
# the opposite: two KiCad nets merged in one LTspice group
merged = 0
for g, pins in lt_groups.items():
    names = {kname[p] for p in pins if p in kname}
    if len(names) > 1:
        merged += 1
        if merged <= 12:
            print('MERGED  ', sorted(names)[:5], sorted(pins)[:6])
print('KiCad nets split:', mism, ' merged nets:', merged)
if missing_pins[:10]:
    print('not drawn e.g.', missing_pins[:10])
