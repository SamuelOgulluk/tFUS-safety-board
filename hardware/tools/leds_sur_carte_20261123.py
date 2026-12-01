"""Voyants de face avant : les quatre LED sont soudees directement sur la carte, a la place du connecteur J26 (feuille support_nucleo).

J26 (JST PHD 2x4) est supprime avec ses liaisons ; D14 a D17 (LED traversantes de 5 mm : verte, rouge, jaune, bleue) reprennent les memes nets :
anode = LED_x_A (apres la resistance de 470 ohm), cathode = LED_x_N (sortie du 74AHCT14).
Usage (racine du projet, KiCad ferme) : kicad python hardware/tools/leds_sur_carte_20261123.py <dossier_projet>
"""
import sys
from pathlib import Path
sys.path.insert(0, 'hardware/tools')
import kicad_edit as ke
from kicad_edit import w, kids, get, Q, Sch

BASE = Path(sys.argv[1] if len(sys.argv) > 1 else 'hardware/board_safety')
ke.BASE = BASE
FILE = 'support_nucleo.kicad_sch'
r = w.parse((BASE / FILE).read_text(encoding='utf8'))
j15 = next(s for s in kids(r, 'symbol') if str([p for p in kids(s, 'property') if p[1] == 'Reference'][0][2]) == 'J15')
PATH = str(get(get(get(j15, 'instances'), 'project'), 'path')[1])
sch = Sch(r, PATH, FILE)
j26 = sch.syms['J26']
at = get(j26, 'at')
X, Y = float(at[1]), float(at[2])
assert not any(k in sch.syms for k in ('D14', 'D15', 'D16', 'D17'))

# --- suppression de J26 et de ses liaisons (fil + etiquette globale a chaque broche)
pins = {k: sch.pp(j26, k) for k in range(1, 9)}
def near(a, b): return abs(a[0] - b[0]) < 0.02 and abs(a[1] - b[1]) < 0.02
removed = 0
for k, p in pins.items():
    for wire in list(kids(r, 'wire')):
        pts = [(float(x[1]), float(x[2])) for x in get(wire, 'pts') if x[0] == 'xy']
        ends = [pts[0], pts[-1]]
        hit = [e for e in ends if near(e, p)]
        if not hit:
            continue
        other = ends[1] if near(ends[0], p) else ends[0]
        for lab in list(kids(r, 'global_label')):
            la = get(lab, 'at')
            if near((float(la[1]), float(la[2])), other) and str(lab[1]).startswith('LED_'):
                r.remove(lab)
                removed += 1
        r.remove(wire)
        removed += 1
r.remove(j26)
print('J26 supprime,', removed, 'elements de liaison retires')

# --- quatre LED
FP = 'LED_THT:LED_D5.0mm'
CH = [('OK', 'GREEN', 'D14', 'verte : tout va bien'), ('FAULT', 'RED', 'D15', 'rouge : defaut / carte pas prete'),
      ('ARMED', 'YELLOW', 'D16', 'jaune : emission autorisee'), ('RF', 'BLUE', 'D17', 'bleue : RF presente')]
sch.text('FRONT PANEL LEDS : SOLDERED ON THE BOARD (through the lid)', X - 12.7, Y - 31.75)
for k, (name, color, ref, role) in enumerate(CH):
    d = sch.add('Device:LED', ref, color, X, Y - 22.86 + k * 15.24, FP, role='Voyant ' + role)
    pa, pk = sch.pp(d, 2), sch.pp(d, 1)
    # anode a droite, cathode a gauche (symbole non tourne)
    sch.net(d, 2, 'LED_%s_A' % name, 'right' if pa[0] > pk[0] else 'left', 3.81)
    sch.net(d, 1, 'LED_%s_N' % name, 'left' if pa[0] > pk[0] else 'right', 3.81)
    print(ref, color, 'anode', pa, 'cathode', pk)
sch.save()
print('ok ->', BASE / FILE)
