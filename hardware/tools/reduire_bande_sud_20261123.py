"""Carte : la bande sud ajoutee pour les connecteurs etait trop haute (26 mm). Les pieces du bas (M8 J27/J28, jack J29, SMA J25, prises J30 a J32, trous H11 a H13)
sont remontees de 10 mm et le contour est raccourci d'autant (bord sud 165,0 -> 155,0 mm). Composants deplaces seulement, rien n'est route.
Usage (racine du projet, KiCad FERME) : kicad python hardware/tools/reduire_bande_sud_20261123.py <pcb_entree> <pcb_sortie>
"""
import sys
import pcbnew

src, dst = sys.argv[1], sys.argv[2]
DY = -10.0
mm, tomm = pcbnew.FromMM, pcbnew.ToMM
b = pcbnew.LoadBoard(src)
OLD = tomm(b.GetBoardEdgesBoundingBox().GetBottom())
assert abs(OLD - 165.0) < 0.1, OLD
tr = [t for t in b.GetTracks() if tomm(t.GetBoundingBox().GetBottom()) > 142.0]
print('pistes dans la bande sud (y > 142) :', len(tr))
for r in ('J27', 'J28', 'J29', 'J25', 'J30', 'J31', 'J32', 'H11', 'H12', 'H13'):
    f = b.FindFootprintByReference(r)
    p = f.GetPosition()
    f.SetPosition(pcbnew.VECTOR2I(p.x, p.y + mm(DY)))
    print(r, 'y', round(tomm(p.y), 2), '->', round(tomm(p.y) + DY, 2))
for d in b.GetDrawings():
    if d.GetLayer() == pcbnew.Edge_Cuts:
        for g, s in ((d.GetStart, d.SetStart), (d.GetEnd, d.SetEnd)):
            q = g()
            if abs(tomm(q.y) - OLD) < 0.05:
                s(pcbnew.VECTOR2I(q.x, mm(OLD + DY)))
area = pcbnew.BOX2I(pcbnew.VECTOR2I(mm(21), mm(125)), pcbnew.VECTOR2I(mm(248), mm(45)))
pcbnew.ZONE_FILLER(b).Fill([z for z in b.Zones() if z.GetBoundingBox().Intersects(area)])
pcbnew.SaveBoard(dst, b)
print('contour : bord sud', OLD, '->', OLD + DY, '\nok ->', dst)
