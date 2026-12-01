"""Route PA_PWR_REQ (U104.1 -> J14.2) dans le PCB du projet, puis remplit les zones.
Usage : kicad python hardware/tools/route_req_20261113.py <dossier_projet>"""
import sys
import pcbnew
from pcbnew import VECTOR2I, FromMM as mm
D = sys.argv[1]
b = pcbnew.LoadBoard(D + '/board_safety.kicad_pcb')


def pad(ref, num):
    for p in b.FindFootprintByReference(ref).Pads():
        if p.GetNumber() == num:
            return p
    raise KeyError((ref, num))


n = b.FindNet('PA_PWR_REQ')
pad('J14', '2').SetNet(n)
exec(open('hardware/tools/route_tr_20261112.py', encoding='utf8').read())
ok = route('PA_PWR_REQ', ('U104', '1'), ('J14', '2'))
if ok:
    pcbnew.ZONE_FILLER(b).Fill([z for z in b.Zones() if not z.GetIsRuleArea()])
    b.Save(D + '/board_safety.kicad_pcb')
    print('sauve')
