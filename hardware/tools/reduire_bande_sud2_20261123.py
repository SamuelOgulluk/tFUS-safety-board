"""Carte : seconde reduction de la bande sud (bord sud 155,0 -> 147,0 mm).

Le contenu de la carte s'arrete vers y = 131 a 134 mm ; seuls les trous de fixation H8 a H10 (y 133-134) et les LED (y 134) descendent plus bas, et ils ne chevauchent
pas les connecteurs en x. M8 J27/J28, jack J29 et SMA J25 remontent de 8 mm (leur corps depasse hors de la carte, comme avant) ; H11 passe de (66 ; 138) a (35 ; 141)
pour ne plus se trouver sous l'embase J27. Composants deplaces seulement, rien n'est route.
Usage (racine du projet, KiCad FERME) : kicad python hardware/tools/reduire_bande_sud2_20261123.py <pcb_entree> <pcb_sortie>
"""
import sys
import pcbnew

src, dst = sys.argv[1], sys.argv[2]
DY = -8.0
mm, tomm = pcbnew.FromMM, pcbnew.ToMM
b = pcbnew.LoadBoard(src)
OLD = tomm(b.GetBoardEdgesBoundingBox().GetBottom())
assert abs(OLD - 155.0) < 0.1, OLD
for r in ('J27', 'J28', 'J29', 'J25'):
    f = b.FindFootprintByReference(r)
    p = f.GetPosition()
    f.SetPosition(pcbnew.VECTOR2I(p.x, p.y + mm(DY)))
    print(r, 'y', round(tomm(p.y), 2), '->', round(tomm(p.y) + DY, 2))
h = b.FindFootprintByReference('H11')
h.SetPosition(pcbnew.VECTOR2I(mm(35.0), mm(141.0)))
for d in b.GetDrawings():
    if d.GetLayer() == pcbnew.Edge_Cuts:
        for g, s in ((d.GetStart, d.SetStart), (d.GetEnd, d.SetEnd)):
            q = g()
            if abs(tomm(q.y) - OLD) < 0.05:
                s(pcbnew.VECTOR2I(q.x, mm(OLD + DY)))
area = pcbnew.BOX2I(pcbnew.VECTOR2I(mm(21), mm(125)), pcbnew.VECTOR2I(mm(248), mm(35)))
pcbnew.ZONE_FILLER(b).Fill([z for z in b.Zones() if z.GetBoundingBox().Intersects(area)])
pcbnew.SaveBoard(dst, b)
print('contour : bord sud', round(OLD, 2), '->', round(OLD + DY, 2), '\nok ->', dst)
