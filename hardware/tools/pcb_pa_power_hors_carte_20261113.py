"""Importe dans le PCB stable les seuls nouveaux composants du canal PA_PWR, groupes et places HORS de la carte (sous le contour).
Rien d'autre n'est modifie : ni les empreintes existantes, ni les pistes, ni les zones.
Groupe 1 (conditions de securite) : U104, R192, C201.   Groupe 2 (sortie isolee) : R194, U106, J25, TP35.
Usage : kicad python hardware/tools/pcb_pa_power_hors_carte_20261113.py <dossier_projet> <netlist.xml>
"""
import sys
import xml.etree.ElementTree as E
import pcbnew
from pcbnew import VECTOR2I, FromMM as mm

D, NET = sys.argv[1], sys.argv[2]
b = pcbnew.LoadBoard(D + '/board_safety.kicad_pcb')
LIB = 'C:/Program Files/KiCad/10.0/share/kicad/footprints/'
X = E.parse(NET)
pins, comps, path = {}, {}, {}
for n in X.findall('./nets/net'):
    for p in n.findall('node'):
        pins[(p.get('ref'), p.get('pin'))] = n.get('name')
for c in X.findall('./components/comp'):
    comps[c.get('ref')] = c
    sp = c.find('sheetpath').get('tstamps') if c.find('sheetpath') is not None else '/'
    ts = (c.findtext('tstamps') or '').split()
    if ts:
        path[c.get('ref')] = sp.rstrip('/') + '/' + ts[0]

bb = b.GetBoardEdgesBoundingBox()
YB = pcbnew.ToMM(bb.GetBottom()) + 14.0      # 14 mm sous le contour de la carte
X0 = 185.0

# (ref, donneur | (bibliotheque, empreinte), x, y, angle)
PLACE = [
    # groupe 1 : conditions de securite
    ('U104', ('Package_TO_SOT_SMD', 'SOT-23-6'), X0 + 12.0, YB + 4.0, 0),
    ('R192', 'R189', X0 + 2.0, YB + 4.0, 0),
    ('C201', 'C198', X0 + 22.0, YB + 4.0, 0),
    # groupe 2 : sortie isolee vers le contacteur
    ('R194', 'R189', X0 + 42.0, YB + 4.0, 0),
    ('U106', ('Package_SO', 'SO-4_4.4x3.9mm_P2.54mm'), X0 + 54.0, YB + 4.0, 0),
    ('J25', 'J18', X0 + 70.0, YB + 6.0, 0),
    ('TP35', 'TP34', X0 + 42.0, YB + 10.0, 0),
]


def net(name):
    n = b.FindNet(name)
    if n is None:
        n = pcbnew.NETINFO_ITEM(b, name)
        b.Add(n)
    return n


for ref, src, x, y, ang in PLACE:
    old = b.FindFootprintByReference(ref)
    if old is not None:
        b.Remove(old)
    if isinstance(src, str):
        f = pcbnew.Cast_to_FOOTPRINT(b.FindFootprintByReference(src).Duplicate(True))
    else:
        f = pcbnew.FootprintLoad(LIB + src[0] + '.pretty', src[1])
        f.SetFPID(pcbnew.LIB_ID(src[0], src[1]))
    f.SetReference(ref)
    f.SetValue(comps[ref].findtext('value'))
    f.SetOrientationDegrees(ang)
    f.SetPosition(VECTOR2I(mm(x), mm(y)))
    if ref in path:
        f.SetPath(pcbnew.KIID_PATH(path[ref]))
    for p in f.Pads():
        nm = pins.get((ref, p.GetNumber()))
        p.SetNetCode(0)
        if nm is not None:
            p.SetNet(net(nm))
    for fld in f.GetFields():
        if fld.GetName() == 'Description':
            fld.SetText('')
        if fld.GetName() == 'Role':
            fld.SetText('Point de test PA_PWR_CMD' if ref == 'TP35' else '')
    if ref == 'C201':
        f.Reference().SetVisible(False)
    b.Add(f)

# titres de groupe sur la couche Fab/serigraphie
for txt, x, y in (('PA_PWR groupe 1 : conditions de securite', X0 - 3.0, YB), ('PA_PWR groupe 2 : sortie isolee vers le contacteur', X0 + 38.0, YB)):
    t = pcbnew.PCB_TEXT(b)
    t.SetText(txt)
    t.SetPosition(VECTOR2I(mm(x), mm(y)))
    t.SetLayer(pcbnew.F_Fab)
    t.SetTextSize(pcbnew.VECTOR2I(mm(1.2), mm(1.2)))
    t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
    b.Add(t)

b.Save(D + '/board_safety.kicad_pcb')
print('ok', [r[0] for r in PLACE], 'y =', round(YB, 1))
