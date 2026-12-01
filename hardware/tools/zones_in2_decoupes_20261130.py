"""Couche 3 (In2.Cu) : supprime les decoupes orphelines des contours de zones (anciennes fenetres sans via ni ilot) qui laissaient des trous.

Conservees : les fenetres des ilots +5V / +3.3V qui alimentent un via, et la barriere sous les convertisseurs U87/U90 (x 203,7-215,3).
La fenetre trop longue autour de U4 est ramenee a la taille de son ilot.
Seuls les contours et le remplissage des zones changent : aucune piste, aucun via, aucune pastille.
Usage (racine du projet, KiCad FERME) : kicad python hardware/tools/zones_in2_decoupes_20261130.py <pcb_entree> <pcb_sortie>
"""
import sys
import pcbnew

src, dst = sys.argv[1], sys.argv[2]
mm, tomm = pcbnew.FromMM, pcbnew.ToMM
b = pcbnew.LoadBoard(src)
IN2 = b.GetLayerID('In2.Cu')
# (xmin, ymin) of the orphan windows
ORPHANS = [(133.2, 61.2), (264.6, 105.7), (260.4, 106.5), (188.7, 93.9), (186.8, 36.8), (186.0, 32.4), (178.5, 88.0),
           (157.1, 80.4), (156.9, 86.1), (121.9, 95.6), (90.9, 106.5), (99.3, 61.6)]
LONG_U4 = (183.8, 97.5)                       # window x 183.8-192.4: reduced to the island of the U4 via
U4_WINDOW = [(183.9, 97.7), (186.9, 97.7), (186.9, 100.8), (183.9, 100.8)]


def points(chain):
    return [(chain.CPoint(k).x, chain.CPoint(k).y) for k in range(chain.PointCount())]


def near(p, q):
    return abs(p[0] - q[0]) < 0.15 and abs(p[1] - q[1]) < 0.15


removed, changed = [], []
for z in b.Zones():
    if z.GetIsRuleArea() or not z.IsOnLayer(IN2):
        continue
    o = z.Outline()
    if o.HoleCount(0) == 0:
        continue
    outer = points(o.Outline(0))
    keep, touched = [], False
    for i in range(o.HoleCount(0)):
        h = points(o.Hole(0, i))
        corner = (tomm(min(p[0] for p in h)), tomm(min(p[1] for p in h)))
        if any(near(corner, q) for q in ORPHANS):
            removed.append(corner)
            touched = True
        elif near(corner, LONG_U4):
            keep.append([(mm(x), mm(y)) for x, y in U4_WINDOW])
            touched = True
        else:
            keep.append(h)
    if not touched:
        continue
    o.RemoveAllContours()
    o.NewOutline()
    for x, y in outer:
        o.Append(x, y, 0)
    for k, h in enumerate(keep):
        o.NewHole(0)
        for x, y in h:
            o.Append(x, y, 0, k)
    z.HatchBorder()
    changed.append(z.GetNetname())
assert len(removed) == len(ORPHANS), (len(removed), removed)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(dst, b)
print('removed', len(removed), 'windows; zones changed:', changed)
