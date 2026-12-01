"""Couche 3 (In2.Cu) : redessine la languette +5V qui alimente les convertisseurs apres le deplacement de U87 et U90.

La languette x 204-215, y 74-104 ne couvrait plus les broches +5V (x = 202,4 et 203,5) et passait sous les broches isolees.
Nouveau contour : x 199,5 a 209,5, y 74 a 132,8 (recouvre le plan +5V sud). Les broches isolees (x >= 212,5) restent hors du plan.
Seuls ce contour et le remplissage des zones changent : aucune piste, aucun via, aucune pastille.
Usage (racine du projet, KiCad FERME) : kicad python hardware/tools/zones_in2_recom_20261130.py <pcb_entree> <pcb_sortie>
"""
import sys
import pcbnew

src, dst = sys.argv[1], sys.argv[2]
mm, tomm = pcbnew.FromMM, pcbnew.ToMM
b = pcbnew.LoadBoard(src)
IN2 = b.GetLayerID('In2.Cu')
found = []
for z in b.Zones():
    if z.GetIsRuleArea() or z.GetLayer() != IN2 or z.GetNetname() != '+5V':
        continue
    ch = z.Outline().Outline(0)
    pts = [(tomm(ch.CPoint(i).x), tomm(ch.CPoint(i).y)) for i in range(ch.PointCount())]
    box = (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))
    if all(abs(a - c) < 0.05 for a, c in zip(box, (204.0, 74.0, 215.0, 104.0))):
        found.append(z)
assert len(found) == 1, len(found)
z = found[0]
ch = z.Outline().Outline(0)
z.Outline().RemoveAllContours()
o = z.Outline()
o.NewOutline()
for x, y in ((199.5, 74.0), (209.5, 74.0), (209.5, 132.8), (199.5, 132.8)):
    o.Append(mm(x), mm(y))
z.SetAssignedPriority(2)   # recouvre le plan +5V sud (meme net)
z.HatchBorder()
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(dst, b)
print('ok ->', dst)
