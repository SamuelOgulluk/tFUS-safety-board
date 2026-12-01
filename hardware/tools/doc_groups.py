"""Regroupe les composants de chaque feuille par bloc titre (texte en tete de bloc) et ecrit documentation/documentation_carte/work/groups.json"""
import sys, glob, json, math
sys.path.insert(0, 'hardware/tools')
from kicad_edit import w, kids, get
SHEETS = {'interverrouillage': 'SAFETY LOGIC / SHUTDOWN', 'detection_rapide': 'FAST RF DETECTION', 'mesures_rms': 'RMS MEASUREMENTS',
          'monitoring_adc': 'ADC MONITORING / LOGGING', 'interface_tomco': 'TOMCO INTERFACE', 'coupure_transducteur': 'TRANSDUCER CUT-OFF',
          'support_nucleo': 'NUCLEO SUPPORT'}
# titres retenus (texte -> nom court) ; les autres textes sont ignores
KEEP = {}
out = {}
for sh, label in SHEETS.items():
    r = w.parse(open(f'hardware/board_safety/{sh}.kicad_sch', encoding='utf8').read())
    titles = []
    for t in kids(r, 'text'):
        a = get(t, 'at')
        size = float([x for x in get(get(t, 'effects'), 'font') if isinstance(x, list) and x[0] == 'size'][1 - 1][1])
        txt = str(t[1])
        if sh == 'monitoring_adc' and txt.startswith('CH'):
            continue
        titles.append((txt, float(a[1]), float(a[2]), size))
    syms = []
    for s in kids(r, 'symbol'):
        lib = str(get(s, 'lib_id')[1])
        if lib.startswith('power:'):
            continue
        at = get(s, 'at')
        ref = [p for p in kids(s, 'property') if p[1] == 'Reference'][0][2]
        val = [p for p in kids(s, 'property') if p[1] == 'Value'][0][2]
        syms.append((str(ref), str(val), float(at[1]), float(at[2]), lib))
    groups = {t[0]: [] for t in titles}
    for ref, val, x, y, lib in syms:
        best, bd = None, 1e9
        for txt, tx, ty, sz in titles:
            if x < tx - 8 or y < ty - 4:
                continue
            d = (y - ty) + 0.6 * (x - tx)
            if d < bd:
                best, bd = txt, d
        if best is None:
            best = titles[0][0]
        groups[best].append((ref, val, round(x, 1), round(y, 1), lib))
    out[sh] = {'label': label, 'groups': [{'title': t[0], 'tx': t[1], 'ty': t[2], 'members': groups[t[0]]} for t in titles]}
json.dump(out, open('documentation/documentation_carte/work/groups.json', 'w'), indent=1)
for sh, d in out.items():
    print('==', sh)
    for g in d['groups']:
        print(f"  {len(g['members']):3d}  {g['title'][:70]}")
