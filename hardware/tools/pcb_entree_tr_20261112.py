"""Place l'entree TR (J24, R190-R192, D13, U102, U103, C200, TP34) sur le PCB et route les liaisons courtes.
Usage : kicad python hardware/tools/pcb_entree_tr_20261112.py <dossier_projet> <netlist.xml>
La liaison longue TR_IN (U103 -> J15 pastille 18) est faite par hardware/tools/route_tr_in_20261112.py.
"""
import sys, math
import xml.etree.ElementTree as E
import pcbnew
from pcbnew import VECTOR2I, FromMM as mm

D = sys.argv[1]
NET = sys.argv[2]
b = pcbnew.LoadBoard(D + '/board_safety.kicad_pcb')
FP = 'C:/Program Files/KiCad/10.0/share/kicad/footprints/'
X = E.parse(NET)
pins = {}
for n in X.findall('./nets/net'):
    for p in n.findall('node'):
        pins[(p.get('ref'), p.get('pin'))] = n.get('name')
comps = {c.get('ref'): c for c in X.findall('./components/comp')}

# (ref, bibliotheque, empreinte, x, y, angle)
PL = [
    ('J24', 'J23', 29.0, 124.0, -90),
    ('R190', 'R189', 66.0, 124.5, 0),
    ('D13', 'D12', 71.0, 124.5, 0),
    ('U102', 'U91', 78.0, 124.5, 0),
    ('R191', 'R189', 85.5, 124.5, 0),
    ('U103', 'U101', 91.0, 124.5, 0),
    ('C200', 'C198', 90.9, 127.2, 0),
    ('TP34', 'TP33', 95.0, 126.9, 0),
]

netcache = {}


def net(name):
    n = b.FindNet(name)
    if n is None:
        n = pcbnew.NETINFO_ITEM(b, name)
        b.Add(n)
    return n


for ref, donor, x, y, ang in PL:
    old = b.FindFootprintByReference(ref)
    if old is not None:
        b.Remove(old)
    f = pcbnew.Cast_to_FOOTPRINT(b.FindFootprintByReference(donor).Duplicate(True))
    f.SetReference(ref)
    c = comps[ref]
    f.SetValue(c.findtext('value'))
    f.SetPosition(VECTOR2I(mm(x), mm(y)))
    f.SetOrientationDegrees(ang)
    b.Add(f)
    for p in f.Pads():
        nm = pins.get((ref, p.GetNumber()))
        p.SetNetCode(0)
        if nm is not None:
            p.SetNet(net(nm))
    for x in f.GetFields():
        if x.GetName() == 'Description':
            x.SetText('')
        if x.GetName() == 'Role':
            x.SetText('Point de test TR_IN' if ref == 'TP34' else '')
    if ref == 'C200':
        f.Reference().SetVisible(False)
    if ref == 'J24':
        for g in list(f.GraphicalItems()):
            if g.GetLayer() == pcbnew.F_SilkS:
                bx = g.GetBoundingBox()
                if pcbnew.ToMM(bx.GetX()) < 22.0 or pcbnew.ToMM(bx.GetBottom()) > 131.4 or pcbnew.ToMM(bx.GetY()) < 23.5:
                    g.SetLayer(pcbnew.F_Fab)


# ----- pistes courtes (F.Cu, 0,25 mm)
W = mm(0.25)


def pad(ref, num):
    f = b.FindFootprintByReference(ref)
    for p in f.Pads():
        if p.GetNumber() == num:
            return p
    raise KeyError((ref, num))


def trk(a, bb, layer=pcbnew.F_Cu, width=W):
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(a)
    t.SetEnd(bb)
    t.SetLayer(layer)
    t.SetWidth(width)
    t.SetNet(a_net[0])
    b.Add(t)


a_net = [None]


def link(r1, n1, r2, n2, via=None):
    p1, p2 = pad(r1, n1), pad(r2, n2)
    a_net[0] = p1.GetNet()
    s, e = p1.GetPosition(), p2.GetPosition()
    # chemin en L : horizontal puis vertical
    m = VECTOR2I(e.x, s.y)
    trk(s, m)
    trk(m, e)


if __name__ == '__main__':
    exec(open(sys.argv[3]).read()) if len(sys.argv) > 3 else None
    b.Save(D + '/board_safety.kicad_pcb')
    print('place', [r[0] for r in PL])
    for r in [p[0] for p in PL]:
        f = b.FindFootprintByReference(r)
        bx = f.GetBoundingBox(False, False)
        print(r, round(pcbnew.ToMM(bx.GetX()), 1), round(pcbnew.ToMM(bx.GetY()), 1), round(pcbnew.ToMM(bx.GetRight()), 1), round(pcbnew.ToMM(bx.GetBottom()), 1),
              [(p.GetNumber(), round(pcbnew.ToMM(p.GetPosition().x), 2), round(pcbnew.ToMM(p.GetPosition().y), 2), p.GetNetname()) for p in f.Pads()])
