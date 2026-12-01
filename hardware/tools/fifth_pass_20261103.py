"""Corrections issues de l'audit du 3/11/2026 (brochage fiches techniques + stocks).
 - R146 499 -> 464 : seuil UV de U63 4,84 V -> 4,74 V (le rail 5 V peut descendre a ~4,88 V).
 - R83 68,1k -> 63,4k : seuil de U44 3,16 V -> 2,97 V (UA78M33 : 3,1-3,5 V sur la plage de temperature).
 - U46 LTC6993HS6-2 (sans stock) -> LTC6993MPS6-2#TRMPBF (meme boitier TSOT-23-6, meme brochage).
 - U1 (UA78M33) alimente depuis le rail 6,5 V au lieu de 12 V : dissipation 8,7 V -> 3,2 V par ampere.
Usage : python hardware/tools/fifth_pass_20261103.py <dossier>"""
import sys
from pathlib import Path

D = Path(sys.argv[1])


def setval(fname, ref, old, new):
    p = D / fname
    lines = p.read_text(encoding='utf8').split('\n')
    hits = [i for i, l in enumerate(lines) if l.strip() == f'(property "Reference" "{ref}"']
    assert len(hits) == 1, (ref, hits)
    j = next(k for k in range(hits[0], hits[0] + 40) if lines[k].strip().startswith('(property "Value"'))
    assert f'"Value" "{old}"' in lines[j], (ref, lines[j])
    lines[j] = lines[j].replace(f'"Value" "{old}"', f'"Value" "{new}"')
    p.write_text('\n'.join(lines), encoding='utf8')


setval('detection_rapide.kicad_sch', 'R146', '499', '464') if False else None
import glob
for f in glob.glob(str(D / '*.kicad_sch')):
    txt = Path(f).read_text(encoding='utf8')
    for ref, old, new in (('R146', '499', '464'), ('R83', '68.1k', '63.4k'), ('U46', 'LTC6993HS6-2#TRMPBF', 'LTC6993MPS6-2#TRMPBF'),
                          ('#PWR010', '+12V', '+6V5')):
        if f'(property "Reference" "{ref}"' in txt:
            setval(Path(f).name, ref, old, new)
            print(Path(f).name, ref, old, '->', new)
