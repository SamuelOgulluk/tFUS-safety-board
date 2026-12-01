"""Canal de coupure de l'alimentation de l'ampli (contacteur secteur externe) sur la feuille support_nucleo.

Deux groupes fonctionnels, composants relies directement par des fils ; etiquettes globales seulement pour les signaux qui
traversent les feuilles (PA_PWR_REQ, PWR5_OK, WD_OK) ; GND et +3.3V par symboles d'alimentation.
  Groupe 1 : PA_PWR_REQ (STM32, J14 pastille 2 = PC10) ET PWR5_OK ET WD_OK -> U104 (ET a 3 entrees), tirage au repos R192, decouplage C201.
  Groupe 2 : sortie U104 -> R194 -> LED du photoMOS U106 (AQY212GS) -> contact sec J25 vers la bobine du contacteur (24 V externe).
Pas de retard materiel : le contacteur s'ouvre >10 ms apres le blanking de la gate et SHUTDOWN (RF deja coupe).
Usage (racine du projet, KiCad ferme) : kicad python hardware/tools/add_pa_power_20261113.py <dossier_projet_destination>
Le fichier source est la version stable sans le canal : documentation/archives/avant_copie_pa_power_20261113/support_nucleo.kicad_sch.
"""
import sys, copy
from pathlib import Path
sys.path.insert(0, 'hardware/tools')
import kicad_edit as ke
from kicad_edit import w, kids, get, Q, Sch

SRC = Path('hardware/board_safety')
BASE = Path(sys.argv[1] if len(sys.argv) > 1 else "hardware/board_safety")
ke.BASE = BASE
FILE = 'support_nucleo.kicad_sch'
ORIG = Path('documentation/archives/avant_copie_pa_power_20261113') / FILE   # version stable sans le canal
r = w.parse((ORIG if ORIG.exists() else SRC / FILE).read_text(encoding='utf8'))
inst = get(get(get(next(s for s in kids(r, 'symbol') if str(get(s, 'lib_id')[1]).startswith('Connector_Generic')), 'instances'), 'project'), 'path')
PATH = str(inst[1])
sch = Sch(r, PATH, FILE)
RES, CAP = 'Resistor_SMD:R_0603_1608Metric', 'Capacitor_SMD:C_0603_1608Metric'
G = 1.27


def g(v):
    return round(v / G) * G


def pins(s, n):
    return sch.pp(s, str(n))


def wire(*pts):
    for a, b in zip(pts, pts[1:]):
        sch.wire(a, b)


# ---- symboles d'alimentation copies de la feuille interverrouillage
src = w.parse((SRC / 'interverrouillage.kicad_sch').read_text(encoding='utf8'))
src_libs = {str(s[1]): s for s in kids(get(src, 'lib_symbols'), 'symbol')}
pwr_n = [7300]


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


def gnd(p, d=2.54):
    q = (p[0], round(p[1] + d, 4))
    sch.wire(p, q)
    pwr('power:GND', *q)


def vcc(p, d=5.08):
    q = (p[0], round(p[1] - d, 4))
    sch.wire(p, q)
    pwr('power:+3.3V', *q)
    return q


def title(x, y, txt):
    """Titre de groupe fonctionnel : simple texte, comme sur les autres feuilles."""
    sch.text(txt, x, y, 1.27)


YC = g(157.48)       # ligne centrale du groupe (sous les etiquettes de J15)

# =================== Groupe 1 : conditions de securite et demande ===================
title(276.86, YC - 30.48, 'REQUEST AND SAFETY CONDITIONS')
u104 = sch.add('74xGxx:74LVC1G11', 'U104', '74LVC1G11', g(330.2), YC, 'Package_TO_SOT_SMD:SOT-23-6')
p1, p3, p6, p4, p5, p2 = [pins(u104, n) for n in (1, 3, 6, 4, 5, 2)]
# entrees : etiquettes seulement pour les signaux d'autres feuilles
xl = g(p1[0] - 3.81)
wire(p6, (xl, p6[1]))
sch.label('WD_OK', (xl, p6[1]), 180)
wire(p3, (xl, p3[1]))
sch.label('PWR5_OK', (xl, p3[1]), 180)
xr = g(281.94)
wire(p1, (xr, p1[1]))
sch.label('PA_PWR_REQ', (xr, p1[1]), 180)
# tirage au repos R192 : pend sur la ligne PA_PWR_REQ, a gauche des etiquettes des deux autres entrees
xj = g(289.56)
r192 = sch.add('Device:R', 'R192', '100k', xj, p1[1] + 3.81, RES)
sch.dot((xj, p1[1]))
gnd(pins(r192, 2))
# alimentation et decouplage
gnd(p2)
top = vcc(p5, 7.62)
c201 = sch.add('Device:C', 'C201', '100nF', g(337.82), top[1] + 3.81, CAP)
wire(top, (pins(c201, 1)[0], top[1]))
sch.dot(top)
gnd(pins(c201, 2))

# textes de U104 a gauche, hors de l'alimentation
for pr in kids(u104, 'property'):
    if pr[1] in ('Reference', 'Value'):
        pa = get(pr, 'at')
        pa[1], pa[2] = ke.num(g(311.15)), ke.num(YC - (19.05 if pr[1] == 'Reference' else 16.51))

# =================== Groupe 2 : sortie isolee vers le contacteur ===================
title(350.52, YC - 30.48, 'ISOLATED OUTPUT TO THE MAINS CONTACTOR')
r194 = sch.add('Device:R', 'R194', '270', g(359.41), p4[1], RES, angle=90)
a1, a2 = pins(r194, 1), pins(r194, 2)
wire(p4, a1)
tapx = g(350.52)
tp = sch.add('Connector:TestPoint', 'TP35', 'PA_PWR_CMD', tapx, p4[1] + 7.62, 'TestPoint:TestPoint_Pad_D1.5mm', role='Point de test PA_PWR_CMD')
t1 = pins(tp, 1)
wire((t1[0], p4[1]), t1)
sch.dot((t1[0], p4[1]))
u106 = sch.add('Relay_SolidState:AQY282GS', 'U106', 'AQY212GS', g(a2[0] + 10.16 + 7.62), p4[1] + 2.54, 'Package_SO:SO-4_4.4x3.9mm_P2.54mm')
l1, l2, o3, o4 = [pins(u106, n) for n in (1, 2, 3, 4)]
wire(a2, l1)
gnd(l2)
j25 = sch.add('Connector:Conn_Coaxial', 'J25', 'SMA 132289', g(o4[0] + 7.62 + 5.08), p4[1],
              'Connector_Coaxial:SMA_Amphenol_132289_EdgeMount')
j1, j2 = pins(j25, 1), pins(j25, 2)
print('J25 pins', j1, j2, 'U106', o3, o4)
wire(o4, j1)
wire(o3, (o3[0] + 3.81, o3[1]), (o3[0] + 3.81, j2[1]), j2) if j2[1] != o3[1] else wire(o3, j2)

# =================== J14 pastille 2 : remplace le no_connect par PA_PWR_REQ ===================
j14 = sch.syms['J14']
p = sch.pp(j14, '2')
for gg in list(r):
    if isinstance(gg, list) and gg and gg[0] == 'no_connect':
        a = get(gg, 'at')
        if abs(float(a[1]) - p[0]) < 0.01 and abs(float(a[2]) - p[1]) < 0.01:
            r.remove(gg)
cx = float(get(j14, 'at')[1])
right = p[0] > cx
q = (p[0] + (7.62 if right else -7.62), p[1])
sch.wire(p, q)
sch.label('PA_PWR_REQ', q, 0 if right else 180)

# parite avec le PCB : pas de champs Role / MPN / Manufacturer / Tolerance (sauf Role du point de test)
for ref in ('U104', 'R194', 'U106', 'J25', 'R192', 'C201', 'TP35'):
    sym = sch.syms[ref]
    for pr in [x for x in sym if isinstance(x, list) and x and x[0] == 'property' and x[1] in ('Role', 'MPN', 'Manufacturer', 'Tolerance')]:
        if not (ref == 'TP35' and pr[1] == 'Role'):
            sym.remove(pr)
sch.save()
print('ok', PATH)
