"""Cree l'empreinte Safety:TO-220F-3_Vertical_Staggered_HV a partir de la TO-220F-3_Vertical de KiCad.

Pastilles rondes de 1,5 mm (perçage 1,2 mm inchange) et broche 2 (drain) decalee de 3,81 mm vers l'exterieur :
espace entre pastilles environ 3,1 mm (contre 0,6 mm). Le drain est plie en quinconce a l'assemblage.
Usage (racine du projet) : "C:/Program Files/KiCad/10.0/bin/python.exe" hardware/tools/make_fp_to220f_staggered_20261104.py
"""
import sys
from pathlib import Path
sys.path.insert(0, 'hardware/tools')
from kicad_edit import w, kids, get, Q

SRC = Path('C:/Program Files/KiCad/10.0/share/kicad/footprints/Package_TO_SOT_THT.pretty/TO-220F-3_Vertical.kicad_mod')
DST = Path('hardware/board_safety/Safety.pretty/TO-220F-3_Vertical_Staggered_HV.kicad_mod')
STAGGER = '3.81'
r = w.parse(SRC.read_text(encoding='utf8'))
r[1] = Q('TO-220F-3_Vertical_Staggered_HV')
d = get(r, 'descr')
d[1] = Q('TO-220F-3 Vertical, RM 2.54 mm, middle pin (drain) staggered by 3.81 mm, 1.5 mm pads: about 3.1 mm pad-to-pad clearance for 400 V. Requires lead forming of pin 2.')
t = get(r, 'tags')
t[1] = Q('TO-220F-3 Vertical staggered HV')
for p in kids(r, 'pad'):
    num = str(p[1])
    p[3] = 'rect' if num == '1' else 'circle'
    get(p, 'size')[1:] = ['1.5', '1.5']
    if num == '2':
        get(p, 'at')[1:] = ['2.54', STAGGER]
# contour de courtoisie agrandi vers le bas, texte de valeur deplace
for g in kids(r, 'fp_rect'):
    if str(get(g, 'layer')[1]) == 'F.CrtYd':
        get(g, 'end')[2] = '4.9'
for pr in kids(r, 'property'):
    if str(pr[1]) == 'Value':
        get(pr, 'at')[2] = '6.6'
DST.write_text(w.out(r) + '\n', encoding='utf8')
print('ok')
