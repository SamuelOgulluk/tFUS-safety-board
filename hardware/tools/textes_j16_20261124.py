"""Textes de serigraphie sous les broches de J16 (RANGE_READBACK_J2, barrette 1x6) : le nom de chaque signal, en vertical, juste sous sa broche.

Broches : 1 NC, 2 GND, 3 GAIN_J1_ACT, 4 GAIN_J2_ACT, 5 OV2_TRIP_MON, 6 GND (reseaux du schema).
Usage (racine du projet, KiCad FERME) : kicad python hardware/tools/textes_j16_20261124.py <pcb_entree> <pcb_sortie>
"""
import sys
import pcbnew

src, dst = sys.argv[1:3]
mm, tomm = pcbnew.FromMM, pcbnew.ToMM
V = pcbnew.VECTOR2I
b = pcbnew.LoadBoard(src)
j = b.FindFootprintByReference('J16')
names = {'1': 'NC', '2': 'GND', '3': 'GAIN_J1_ACT', '4': 'GAIN_J2_ACT', '5': 'OV2_TRIP_MON', '6': 'GND'}
pads = {p.GetNumber(): (tomm(p.GetPosition().x), tomm(p.GetPosition().y), tomm(p.GetBoundingBox().GetBottom())) for p in j.Pads()}
# bas du boitier de J16 (silkscreen compris)
fb = j.GetBoundingBox(False)
y_bottom = tomm(fb.GetBottom())
print('J16 : bas du composant a y = %.2f' % y_bottom)

def box(o):
    q = o.GetBoundingBox()
    return (tomm(q.GetX()), tomm(q.GetY()), tomm(q.GetRight()), tomm(q.GetBottom()))

def obstacles():
    out = []
    for f in b.GetFootprints():
        for p in f.Pads():
            out.append(box(p))
        for g in f.GraphicalItems():
            if g.GetLayer() == pcbnew.F_SilkS:
                out.append(box(g))
        for fld in (f.Reference(), f.Value()):
            if fld.IsVisible() and fld.GetLayer() == pcbnew.F_SilkS:
                out.append(box(fld))
    for d in b.GetDrawings():
        if d.GetLayer() == pcbnew.F_SilkS:
            out.append(box(d))
    for t in b.GetTracks():
        if type(t).__name__ == 'PCB_VIA':
            out.append(box(t))
    return out

def hits(a, c):
    return a[2] > c[0] and a[0] < c[2] and a[3] > c[1] and a[1] < c[3]

obs = obstacles()
placed = []
for num in ('1', '2', '3', '4', '5', '6'):
    x, y, pb = pads[num]
    t = pcbnew.PCB_TEXT(b)
    t.SetLayer(pcbnew.F_SilkS)
    t.SetText(names[num])
    t.SetTextSize(V(mm(0.9), mm(0.9)))
    t.SetTextThickness(mm(0.13))
    t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER)
    t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
    t.SetTextAngleDegrees(90)
    t.SetPosition(V(mm(x), mm(y_bottom + 5)))
    q = box(t)
    length = q[3] - q[1]
    ok = False
    for d in (0.5, 0.8, 1.2, 1.8):
        top = max(y_bottom, pb) + d
        t.SetPosition(V(mm(x), mm(top + length / 2)))
        nb = box(t)
        if not any(hits(nb, o) for o in obs + placed):
            ok = True
            break
    if ok:
        b.Add(t)
        placed.append(nb)
        print('broche', num, names[num], ': texte en x = %.2f, y de %.1f a %.1f' % (x, nb[1], nb[3]))
    else:
        print('broche', num, names[num], ': AUCUNE PLACE')
pcbnew.SaveBoard(dst, b)
print('ok ->', dst)
