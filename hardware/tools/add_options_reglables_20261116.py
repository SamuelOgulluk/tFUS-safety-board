"""Ajoute cinq composants optionnels (DNP) pour pouvoir ajuster la carte apres les mesures, sans toucher a l'existant.

Feuille detection_rapide : C202 sur RF_CMP et C203 sur RF2_CMP (condensateur shunt vers GND a l'entree des comparateurs).
Feuille coupure_transducteur : R195 (SER_VH/SER_SRC), R196 (SHT_VH/SHT_SRC), R197 (DUM_VH/DUM_SRC) : charge minimale des
alimentations isolees RECOM.
Tous sont DNP : la carte se comporte comme avant tant qu'on ne les monte pas.
Style des feuilles : composants passifs verticaux, signaux par etiquettes globales, GND par symbole d'alimentation,
titre de groupe en texte simple (comme hardware/tools/add_pa_power_20261113.py).
Usage (KiCad ferme) : kicad python hardware/tools/add_options_reglables_20261116.py <dossier_projet_destination>
"""
import sys, copy
from pathlib import Path
sys.path.insert(0, 'hardware/tools')
import kicad_edit as ke
from kicad_edit import w, kids, get, Q, Sch

BASE = Path(sys.argv[1] if len(sys.argv) > 1 else 'hardware/board_safety')
ke.BASE = BASE
CAP, RES = 'Capacitor_SMD:C_0603_1608Metric', 'Resistor_SMD:R_1206_3216Metric'


def open_sheet(fname):
    r = w.parse((BASE / fname).read_text(encoding='utf8'))
    first = next(s for s in kids(r, 'symbol') if get(s, 'instances') is not None and not str(get(s, 'lib_id')[1]).startswith('power:'))
    path = str(get(get(get(first, 'instances'), 'project'), 'path')[1])
    return r, Sch(r, path, fname), path


def gnd_symbol_factory(r, sch, path):
    base = next(s for s in kids(r, 'symbol') if str(get(s, 'lib_id')[1]) == 'power:GND')
    import re
    nums = [int(m.group(1)) for s in kids(r, 'symbol') for pr in kids(s, 'property') if pr[1] == 'Reference' for m in [re.match(r'#PWR(\d+)', str(pr[2]))] if m]
    n = [max(nums + [0]) + 1]

    def pwr_gnd(x, y):
        s = copy.deepcopy(base)
        ref = '#PWR%d' % n[0]
        n[0] += 1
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
        s[s.index(old)] = ['instances', ['project', Q('board_safety'), ['path', Q(path), ['reference', Q(ref)], ['unit', '1']]]]
        r.append(s)
    return pwr_gnd


def set_dnp(sym):
    get(sym, 'dnp')[1] = 'yes'


def side_text(sym, x, y):
    """Reference et valeur a droite du composant vertical (comme C47/R176 sur ces feuilles), pour ne pas chevaucher les etiquettes."""
    for pr in kids(sym, 'property'):
        if pr[1] in ('Reference', 'Value'):
            pa = get(pr, 'at')
            pa[1], pa[2], pa[3] = ke.num(x + 2.54), ke.num(y - 1.27 if pr[1] == 'Reference' else y + 1.27), '0'
            ef = get(pr, 'effects')
            if get(ef, 'justify') is None:
                ef.append(['justify', 'left'])


def clean(sch, ref):
    sym = sch.syms[ref]
    for pr in [x for x in sym if isinstance(x, list) and x and x[0] == 'property' and x[1] in ('Role', 'MPN', 'Manufacturer', 'Tolerance')]:
        sym.remove(pr)


# ===================== detection_rapide : shunts optionnels sur RF_CMP / RF2_CMP =====================
r, sch, path = open_sheet('detection_rapide.kicad_sch')
pwr_gnd = gnd_symbol_factory(r, sch, path)
sch.text('OPTIONAL SHUNT FILTERS AT THE COMPARATOR INPUTS (DNP)', 228.6, 83.82, 1.27)
sch.text('Fit only after bench measurement of the RF_CMP noise. Not fitted = unchanged detection.', 228.6, 86.36, 1.0)
for ref, net, x, y in (('C202', 'RF_CMP', 243.84, 96.52), ('C203', 'RF2_CMP', 548.64, 86.36)):
    if ref == 'C203':
        sch.text('OPTIONAL SHUNT FILTER (DNP)', 535.94, 73.66, 1.27)
    c = sch.add('Device:C', ref, '10pF', x, y, CAP)
    set_dnp(c)
    clean(sch, ref)
    side_text(c, x, y)
    p1, p2 = sch.pp(c, 1), sch.pp(c, 2)
    up = (p1[0], round(p1[1] - 2.54, 4))
    sch.wire(p1, up)
    sch.label(net, up, 0)
    dn = (p2[0], round(p2[1] + 2.54, 4))
    sch.wire(p2, dn)
    pwr_gnd(*dn)
sch.save()

# ===================== coupure_transducteur : charge minimale des alimentations isolees =====================
r, sch, path = open_sheet('coupure_transducteur.kicad_sch')
pwr_gnd = gnd_symbol_factory(r, sch, path)
for ref, hi, lo, x, y in (('R195', 'SER_VH', 'SER_SRC', 269.24, 57.15),
                          ('R196', 'SHT_VH', 'SHT_SRC', 269.24, 133.35),
                          ('R197', 'DUM_VH', 'DUM_SRC', 350.52, 233.68)):
    sch.text('OPTIONAL MINIMUM LOAD (DNP)', x - 7.62, y - 12.7, 1.0)
    rr = sch.add('Device:R', ref, '3.3k', x, y, RES)
    set_dnp(rr)
    clean(sch, ref)
    side_text(rr, x, y)
    p1, p2 = sch.pp(rr, 1), sch.pp(rr, 2)
    up = (p1[0], round(p1[1] - 2.54, 4))
    sch.wire(p1, up)
    sch.label(hi, up, 0)
    dn = (p2[0], round(p2[1] + 2.54, 4))
    sch.wire(p2, dn)
    sch.label(lo, dn, 0)
sch.save()
print('ok')
