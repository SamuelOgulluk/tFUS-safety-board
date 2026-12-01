"""Entree BNC TR (declenchement IRM) sur la feuille support_nucleo : BNC J24 -> optocoupleur -> Nucleo PB6.

Version 2 : composants relies par fils (pas d'etiquettes partout), symboles d'alimentation +3.3V / GND comme les autres feuilles,
etiquettes seulement pour les noms de net utilises ailleurs (MRI_SIG, MRI_GND, TR_LED_A, TR_RAW) et le port TR_IN.
Usage (racine du projet, KiCad ferme) :
    "C:/Program Files/KiCad/10.0/bin/python.exe" hardware/tools/add_entree_tr_20261112.py <dossier_projet>
"""
import sys, copy
from pathlib import Path
sys.path.insert(0, 'hardware/tools')
import kicad_edit as ke
from kicad_edit import w, kids, get, Q, Sch

BASE = Path(sys.argv[1] if len(sys.argv) > 1 else "hardware/board_safety")
ke.BASE = BASE
FILE = 'support_nucleo.kicad_sch'
r = w.parse((BASE / FILE).read_text(encoding='utf8'))
inst = get(get(get(next(s for s in kids(r, 'symbol') if str(get(s, 'lib_id')[1]).startswith('Connector_Generic')), 'instances'), 'project'), 'path')
PATH = str(inst[1])
sch = Sch(r, PATH, FILE)
RES, CAP = 'Resistor_SMD:R_0603_1608Metric', 'Capacitor_SMD:C_0603_1608Metric'


def pins(s, n):
    return sch.pp(s, str(n))


def wire(*pts):
    for a, b in zip(pts, pts[1:]):
        sch.wire(a, b)


# ---- symboles d'alimentation copies de la feuille interverrouillage
src = w.parse((BASE / 'interverrouillage.kicad_sch').read_text(encoding='utf8'))
src_libs = {str(s[1]): s for s in kids(get(src, 'lib_symbols'), 'symbol')}
pwr_n = [7100]


def pwr(libid, x, y):
    if not any(str(s[1]) == libid for s in kids(sch.libs, 'symbol')):
        sch.libs.append(copy.deepcopy(src_libs[libid]))
    base = next(s for s in kids(src, 'symbol') if str(get(s, 'lib_id')[1]) == libid)
    s = copy.deepcopy(base)
    pwr_n[0] += 1
    ref = '#PWR%d' % pwr_n[0]
    a = get(s, 'at')
    dx, dy = x - float(a[1]), y - float(a[2])
    for pr in kids(s, 'property'):
        pa = get(pr, 'at')
        pa[1], pa[2] = ke.num(float(pa[1]) + dx), ke.num(float(pa[2]) + dy)
    a[1], a[2] = ke.num(x), ke.num(y)
    s[s.index(get(s, 'uuid'))] = ke.uid()
    for p in kids(s, 'pin'):
        p[2] = ke.uid()
    for p in kids(s, 'property'):
        if p[1] == 'Reference':
            p[2] = Q(ref)
    old = get(s, 'instances')
    s[s.index(old)] = ['instances', ['project', Q('board_safety'), ['path', Q(PATH), ['reference', Q(ref)], ['unit', '1']]]]
    r.append(s)
    return (x, y)


G = 2.54
X0, Y = 109.22, 55.88
sch.text('MRI TR INPUT', X0, Y - 35.56, 1.27)
sch.text('MRI SIDE (ISOLATED)', X0, Y - 15.24, 1.0)
sch.text('NUCLEO SIDE (3.3 V)', X0 + 58.42, Y - 30.48, 1.0)

# ---- cote IRM
j = sch.add('Connector:Conn_Coaxial', 'J24', 'BNC 031-5539', X0 + 5.08, Y, 'Connector_Coaxial:BNC_Amphenol_031-5539_Vertical')
j.insert(j.index(get(j, 'at')) + 1, ['mirror', 'y'])
cx = float(get(j, 'at')[1])
p1 = (round(2 * cx - pins(j, 1)[0], 4), pins(j, 1)[1])   # miroir : broche 1 a droite
p2 = (round(2 * cx - pins(j, 2)[0], 4), pins(j, 2)[1])

r190 = sch.add('Device:R', 'R190', '470', X0 + 30.48, Y, RES, angle=90)
a1, a2 = pins(r190, 1), pins(r190, 2)
wire(p1, a1)
sch.label('MRI_SIG', (p1[0] + 3.81, Y), 0)

d13 = sch.add('Device:D', 'D13', '1N4148WS', X0 + 48.26, Y + 7.62, 'Diode_SMD:D_SOD-323', angle=90)
k_, an_ = pins(d13, 1), pins(d13, 2)
if k_[1] > an_[1]:
    d13[d13.index(get(d13, 'at'))][3] if False else None
    get(d13, 'at')[3] = '270'
    k_, an_ = pins(d13, 1), pins(d13, 2)
op = sch.add('Isolator:TLP291', 'U102', 'TLP291', X0 + 66.04, Y + 2.54, 'Package_SO:SOIC-4_4.55x2.6mm_P1.27mm')
o1, o2, o3, o4 = [pins(op, n) for n in (1, 2, 3, 4)]
nodeA = (k_[0], Y)
wire(a2, nodeA, o1)
sch.dot(nodeA)
sch.label('TR_LED_A', (a2[0] + 1.27, Y), 0)
wire(nodeA, k_)
BUS = Y + 17.78
wire(an_, (an_[0], BUS))
wire(p2, (p2[0], BUS), (o2[0] - 2.54, BUS), (o2[0] - 2.54, o2[1]), o2)
sch.dot((an_[0], BUS))
sch.label('MRI_GND', (p2[0] + 7.62, BUS), 0)

# ---- cote Nucleo
wire(o3, (o3[0], o3[1] + 5.08))
pwr('power:GND', o3[0], o3[1] + 5.08)
nodeB = (o4[0] + 12.7, Y)
r191 = sch.add('Device:R', 'R191', '2.2k', nodeB[0], Y - 12.7, RES)
b1, b2 = pins(r191, 1), pins(r191, 2)
wire(o4, nodeB, (nodeB[0] + 10.16, Y))
sch.dot(nodeB)
wire(b2, nodeB)
sch.label('TR_RAW', (o4[0] + 2.54, Y), 0)
u3 = sch.add('74xGxx:74LVC1G14', 'U103', '74LVC1G14', nodeB[0] + 20.32, Y, 'Package_TO_SOT_SMD:SOT-23-5')
u1, u2, u3p, u4, u5 = [pins(u3, n) for n in (1, 2, 3, 4, 5)]
wire((nodeB[0] + 10.16, Y), u2)
sch.nc(u3, '1')
RAIL = Y - 25.4
wire(b1, (b1[0], RAIL), (u5[0], RAIL), u5)
sch.dot((b1[0], RAIL))
cap = sch.add('Device:C', 'C200', '100nF', b1[0] + 10.16, Y - 17.78, CAP)
c1, c2 = pins(cap, 1), pins(cap, 2)
wire(c1, (c1[0], RAIL))
sch.dot((c1[0], RAIL))
pwr('power:+3.3V', c1[0], RAIL - 2.54) if False else None
wire((c1[0], RAIL), (c1[0], RAIL - 5.08))
pwr('power:+3.3V', c1[0], RAIL - 5.08)
wire(c2, (c2[0], c2[1] + 5.08))
pwr('power:GND', c2[0], c2[1] + 5.08)
wire(u3p, (u3p[0], u3p[1] + 5.08))
pwr('power:GND', u3p[0], u3p[1] + 5.08)
tp = sch.add('Connector:TestPoint', 'TP34', 'TR_IN', u4[0] + 7.62, Y + 7.62, 'TestPoint:TestPoint_Pad_D1.5mm', role='Point de test TR_IN')
t1 = pins(tp, 1)
out = (u4[0] + 15.24, Y)
wire(u4, out)
wire((t1[0], Y), t1)
sch.dot((t1[0], Y))
sch.label('TR_IN', out, 0)

# ---- liaison vers J15 broche 18 : remplace le no_connect
j15 = sch.syms['J15']
p = sch.pp(j15, '18')
for g in list(r):
    if isinstance(g, list) and g and g[0] == 'no_connect':
        a = get(g, 'at')
        if abs(float(a[1]) - p[0]) < 0.01 and abs(float(a[2]) - p[1]) < 0.01:
            r.remove(g)
q = (p[0] + 7.62, p[1])
sch.wire(p, q)
sch.label('TR_IN', q, 0)

# parite avec le PCB : pas de champs Role / MPN / Manufacturer / Tolerance (sauf Role du point de test)
for ref in ('J24', 'R190', 'D13', 'U102', 'R191', 'U103', 'C200', 'TP34'):
    sym = sch.syms[ref]
    for pr in [x for x in sym if isinstance(x, list) and x and x[0] == 'property' and x[1] in ('Role', 'MPN', 'Manufacturer', 'Tolerance')]:
        if not (ref == 'TP34' and pr[1] == 'Role'):
            sym.remove(pr)
OFF = {'J24': 6.35, 'R190': 3.81, 'D13': 3.81, 'U102': 6.35, 'R191': 3.81, 'U103': 7.62, 'C200': 3.81, 'TP34': 3.81}
for ref, dy in OFF.items():
    sym = sch.syms[ref]
    at = get(sym, 'at')
    x, y = float(at[1]), float(at[2])
    side = ref in ('R191', 'C200', 'TP34')
    for pr in kids(sym, 'property'):
        if pr[1] in ('Reference', 'Value'):
            pa = get(pr, 'at')
            if ref == 'D13':
                pa[1], pa[2], pa[3] = ke.num(x - 14.5), ke.num(y - (1.27 if pr[1] == 'Reference' else -1.27)), at[3]
            elif side:
                pa[1], pa[2], pa[3] = ke.num(x + (5.08 if ref == 'C200' else 3.81)), ke.num(y - (1.27 if pr[1] == 'Reference' else -1.27)), at[3]
            else:
                pa[1], pa[2], pa[3] = ke.num(x), ke.num(y - dy - (2.54 if pr[1] == 'Reference' else 0)), at[3]
sch.save()
print('ok', PATH)
