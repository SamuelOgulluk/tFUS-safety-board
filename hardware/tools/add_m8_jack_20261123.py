"""Embases M8 (arret d'urgence externe voies 1 et 2) et jack 12 V sur la carte.

Les deux boucles d'arret d'urgence sont des contacts NF en serie. Chaque embase M8 est inseree EN SERIE dans sa boucle (une fiche de rebouclage ou un
bouton externe ferme la boucle ; sans fiche, la boucle est ouverte = arret) :
  voie 1 : J18 broche 2 --ESTOP1_A-- [M8 J27 broches 1-3] --ESTOP1_B-- R162 (le fil direct J18/2 -> R162/2 est coupe)
  voie 2 : J19 broche 1 --ESTOP2_A-- [M8 J28 broches 1-3] --TOMCO_AUX5_AU-- U4/11 (l'etiquette de J19/1 est renommee)
Jack 12 V (J29) : en parallele sur J4 (+12V_IN / GND), centre positif.
Usage (racine du projet, KiCad ferme) : kicad python hardware/tools/add_m8_jack_20261123.py <dossier_projet>
"""
import sys
from pathlib import Path
sys.path.insert(0, 'hardware/tools')
import kicad_edit as ke
from kicad_edit import w, kids, get, Q, Sch

BASE = Path(sys.argv[1] if len(sys.argv) > 1 else 'hardware/board_safety')
ke.BASE = BASE


def near(a, b): return abs(a[0] - b[0]) < 0.02 and abs(a[1] - b[1]) < 0.02


def load(file, anchor_ref):
    r = w.parse((BASE / file).read_text(encoding='utf8'))
    sym = next(s for s in kids(r, 'symbol') if str([p for p in kids(s, 'property') if p[1] == 'Reference'][0][2]) == anchor_ref)
    path = str(get(get(get(sym, 'instances'), 'project'), 'path')[1])
    return r, Sch(r, path, file)


def connected(r, start):
    seen, comp, changed = [start], [], True
    wires = [(wv, [(float(x[1]), float(x[2])) for x in get(wv, 'pts') if x[0] == 'xy']) for wv in kids(r, 'wire')]
    while changed:
        changed = False
        for wv, pts in wires:
            if wv in [c[0] for c in comp]:
                continue
            if any(near(p, q) for p in pts for q in seen):
                comp.append((wv, pts)); seen += pts; changed = True
    return comp, seen


# --- voie 1 : couper le fil J18/2 - R162/2 (feuille interverrouillage)
r, sch = load('interverrouillage.kicad_sch', 'J18')
pj, pr = sch.pp(sch.syms['J18'], 2), sch.pp(sch.syms['R162'], 2)
comp, seen = connected(r, pj)
assert any(near(pr, q) for q in seen) and len(comp) == 1, (len(comp), seen)
r.remove(comp[0][0])
sch.net(sch.syms['J18'], 2, 'ESTOP1_A', 'right', 2.54)
sch.net(sch.syms['R162'], 2, 'ESTOP1_B', 'down', 1.27)   # court : le fil J18/1 - R163/1 passe 2,54 mm plus bas
sch.save()
print('voie 1 : fil coupe, etiquettes ESTOP1_A (J18/2) et ESTOP1_B (R162/2)')

# --- voie 2 : renommer l'etiquette TOMCO_AUX5_AU liee a J19/1 (feuille interface_tomco)
r, sch = load('interface_tomco.kicad_sch', 'J19')
p1 = sch.pp(sch.syms['J19'], 1)
comp, seen = connected(r, p1)
done = 0
for lab in kids(r, 'global_label'):
    a = get(lab, 'at')
    if str(lab[1]) == 'TOMCO_AUX5_AU' and any(near((float(a[1]), float(a[2])), q) for q in seen):
        lab[1] = Q('ESTOP2_A'); done += 1
assert done == 1, done
sch.save()
print('voie 2 : etiquette de J19/1 renommee ESTOP2_A')

# --- composants (feuille support_nucleo)
r, sch = load('support_nucleo.kicad_sch', 'J15')
X0, Y0 = 349.25, 60.96
M8FP, JKFP = 'Connector_Amphenol:Amphenol_M8S-03PMMR-SF8001', 'Connector_BarrelJack:BarrelJack_CUI_PJ-102AH_Horizontal'
sch.text('EXTERNAL E-STOP M8 SOCKETS (IN SERIES IN EACH LOOP) AND 12 V JACK', X0 - 10.16, Y0 - 15.24)
for k, (ref, val, a, b) in enumerate([('J27', 'M8_ESTOP_EXT1', 'ESTOP1_A', 'ESTOP1_B'), ('J28', 'M8_ESTOP_EXT2', 'ESTOP2_A', 'TOMCO_AUX5_AU')]):
    assert ref not in sch.syms
    j = sch.add('Connector_Generic:Conn_01x03', ref, val, X0, Y0 + 25.4 * k, M8FP, role='Embase M8 : arret d urgence externe (en serie dans la boucle)')
    sch.net(j, 1, a, 'left', 3.81)
    sch.net(j, 3, b, 'left', 3.81)
    sch.nc(j, 2)
assert 'J29' not in sch.syms
jk = sch.add('Connector:Barrel_Jack_Switch', 'J29', 'JACK_12V', X0, Y0 + 60.96, JKFP, role='Jack 12 V 5,5 / 2,1 mm centre positif, en parallele sur J4')
sch.net(jk, 1, '+12V_IN', 'left', 3.81)
sch.net(jk, 2, 'GND', 'left', 3.81)
sch.nc(jk, 3)
sch.save()
print('J27, J28 (M8) et J29 (jack) ajoutes')
