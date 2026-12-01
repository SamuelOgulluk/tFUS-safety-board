"""Suite du routage PA_PWR : relie les 3 broches d'alimentation restees sans via aux vias de plan voisins (meme net).
Usage : kicad python hardware/tools/route_pa_power_suite_20261113.py <dossier_projet>"""
import sys
import pcbnew
from pcbnew import VECTOR2I, FromMM as mm
D = sys.argv[1]
b = pcbnew.LoadBoard(D + '/board_safety.kicad_pcb')


def pad(ref, num):
    f = b.FindFootprintByReference(ref)
    for p in f.Pads():
        if p.GetNumber() == num:
            return p
    raise KeyError((ref, num))


exec(open('hardware/tools/route_tr_20261112.py', encoding='utf8').read())
for nm, a, c in [('GND', ('U104', '2'), ('R192', '2')), ('+3.3V', ('U104', '5'), ('C201', '1')), ('GND', ('U106', '2'), ('R192', '2'))]:
    route(nm, a, c)
filler = pcbnew.ZONE_FILLER(b)
filler.Fill(b.Zones())
b.Save(D + '/board_safety.kicad_pcb')
print('sauve')
