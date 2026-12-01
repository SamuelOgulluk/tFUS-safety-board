"""Boutons montes sur le couvercle : prises debranchables sur la carte (le boitier doit s'ouvrir facilement, rien n'est soude aux boutons).

J30 STOP_BTN (JST XH 2 broches) en parallele sur le poussoir SW1 (STOP_N / GND) ; J31 ARM_BTN en parallele sur SW2 (+3,3 V / ARM_SW) ;
J32 PWR_BTN en serie dans le chemin du jack 12 V (J29 -> +12V_JACK -> bouton marche -> +12V_IN) : sans fiche, le jack n'alimente pas la carte (J4 reste en parallele).
Usage (racine du projet, KiCad ferme) : kicad python hardware/tools/add_prises_boutons_20261123.py <dossier_projet>
"""
import sys
from pathlib import Path
sys.path.insert(0, 'hardware/tools')
import kicad_edit as ke
from kicad_edit import w, kids, get, Q, Sch

BASE = Path(sys.argv[1] if len(sys.argv) > 1 else 'hardware/board_safety')
ke.BASE = BASE


def near(a, b, tol=0.02): return abs(a[0] - b[0]) < tol and abs(a[1] - b[1]) < tol


def load(file, anchor_ref):
    r = w.parse((BASE / file).read_text(encoding='utf8'))
    sym = next(s for s in kids(r, 'symbol') if str([p for p in kids(s, 'property') if p[1] == 'Reference'][0][2]) == anchor_ref)
    return r, Sch(r, str(get(get(get(sym, 'instances'), 'project'), 'path')[1]), file)


def on_wire(r, p):
    for wv in kids(r, 'wire'):
        pts = [(float(x[1]), float(x[2])) for x in get(wv, 'pts') if x[0] == 'xy']
        for a, b in zip(pts, pts[1:]):
            dx, dy = b[0] - a[0], b[1] - a[1]
            L = dx * dx + dy * dy
            u = 0 if L == 0 else max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L))
            if abs(p[0] - (a[0] + u * dx)) < 0.05 and abs(p[1] - (a[1] + u * dy)) < 0.05:
                return True
    return False


# --- SW2 : etiquette ARM_SW sur sa broche 2 (feuille interverrouillage)
r, sch = load('interverrouillage.kicad_sch', 'SW2')
sw2 = sch.syms['SW2']
p2 = sch.pp(sw2, 2)
done = False
for d in ('left', 'right', 'up', 'down'):
    for L in (2.54, 3.81, 5.08):
        dx, dy = {'left': (-L, 0), 'right': (L, 0), 'up': (0, -L), 'down': (0, L)}[d]
        q = (p2[0] + dx, p2[1] + dy)
        if not on_wire(r, q) and not done:
            sch.net(sw2, 2, 'ARM_SW', d, L); done = True; print('SW2/2 : etiquette ARM_SW (', d, L, ')')
assert done
sch.save()

# --- prises + modification du jack (feuille support_nucleo)
r, sch = load('support_nucleo.kicad_sch', 'J15')
JST = 'Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical'
j29 = sch.syms['J29']
pj = sch.pp(j29, 1)
n = 0
for lab in kids(r, 'global_label'):
    a = get(lab, 'at')
    if str(lab[1]) == '+12V_IN' and abs(float(a[1]) - pj[0]) < 5 and abs(float(a[2]) - pj[1]) < 5:
        lab[1] = Q('+12V_JACK'); n += 1
assert n == 1, n
X0, Y0 = 349.25, 60.96 + 25.4 * 3 + 15.24
for k, (ref, val, a, b, role) in enumerate([
        ('J30', 'STOP_BTN', 'STOP_N', 'GND', 'Prise debranchable : bouton STOP du couvercle (en parallele sur SW1)'),
        ('J31', 'ARM_BTN', '+3.3V', 'ARM_SW', 'Prise debranchable : bouton ARM du couvercle (en parallele sur SW2)'),
        ('J32', 'PWR_BTN', '+12V_JACK', '+12V_IN', 'Prise debranchable : bouton marche du couvercle (en serie entre le jack et la carte)')]):
    assert ref not in sch.syms
    j = sch.add('Connector_Generic:Conn_01x02', ref, val, X0, Y0 + 15.24 * k, JST, role=role)
    sch.net(j, 1, a, 'left', 3.81)
    sch.net(j, 2, b, 'left', 3.81)
sch.save()
print('J30, J31, J32 ajoutees ; jack -> +12V_JACK')
