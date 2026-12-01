"""Agrandit la carte vers le sud (rectangle, plus de languette) et aligne les composants des voyants. Aucun routage."""
import pcbnew
from pcbnew import VECTOR2I
FM = lambda v: pcbnew.FromMM(float(v)); mm = pcbnew.ToMM
b = pcbnew.LoadBoard('board_safety.kicad_pcb')
NEW_Y1 = 150.0
D = NEW_Y1 - 133.74
segs = [d for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]
for d in segs: b.Remove(d)
pts = [(21.0, 24.26), (269.0, 24.26), (269.0, NEW_Y1), (21.0, NEW_Y1)]
for (xa, ya), (xb, yb) in zip(pts, pts[1:] + pts[:1]):
    sg = pcbnew.PCB_SHAPE(b); sg.SetShape(pcbnew.SHAPE_T_SEGMENT); sg.SetLayer(pcbnew.Edge_Cuts); sg.SetWidth(FM(0.05))
    sg.SetStart(VECTOR2I(FM(xa), FM(ya))); sg.SetEnd(VECTOR2I(FM(xb), FM(yb))); b.Add(sg)
zs = [z for z in b.Zones() if z.GetNetname() == 'GND' and z.IsOnLayer(pcbnew.B_Cu) and not z.GetIsRuleArea()]
for z in zs:
    o = z.Outline(); o.RemoveAllContours()
    lc = pcbnew.SHAPE_LINE_CHAIN()
    for x, y in [(21.8, 23.8), (268.2, 23.8), (268.2, NEW_Y1 - 0.8), (21.8, NEW_Y1 - 0.8)]: lc.Append(FM(x), FM(y))
    lc.SetClosed(True); o.AddOutline(lc); z.SetNeedRefill(True)
fps = {f.GetReference(): f for f in b.GetFootprints()}
j = fps['J25']; j.SetPosition(VECTOR2I(j.GetX(), j.GetY() + FM(D)))
Y = 142.0
place = {'U107': (213.0, Y, 0), 'C209': (221.0, Y, 90), 'R212': (226.0, Y, 90), 'R213': (230.0, Y, 90), 'R214': (234.0, Y, 90), 'R215': (238.0, Y, 90), 'J26': (244.0, 141.0, 0)}
for r, (x, y, rot) in place.items():
    f = fps[r]; f.SetPosition(VECTOR2I(FM(x), FM(y))); f.SetOrientationDegrees(rot)
b.Save('board_safety.kicad_pcb')
print('ok : carte jusqu a y = %.1f, J25 deplace de %.2f mm' % (NEW_Y1, D))
