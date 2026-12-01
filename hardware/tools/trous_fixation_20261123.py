"""Fixation de la carte : six trous M3 supplementaires (H8 a H13) repartis sur la carte.

Les quatre trous M3 existants (H4 a H7) sont tous a l'est (x >= 193 mm) : la moitie ouest et la bande sud etaient maintenues par de simples portees de bord.
Les nouveaux trous sont poses au plus pres de six points d'appui (O-N-S), a l'ecart des pistes et des composants, et hors de l'emprise de la Nucleo
(les vis se mettent par le dessus). Meme empreinte que H4 (MountingHole_3.2mm_M3). Rien n'est route.
Usage (racine du projet, KiCad FERME) : kicad python hardware/tools/trous_fixation_20261123.py <pcb_entree> <pcb_sortie>
"""
import math
import sys
import pcbnew

src, dst = sys.argv[1], sys.argv[2]
mm, tomm = pcbnew.FromMM, pcbnew.ToMM
b = pcbnew.LoadBoard(src)
ALL = list(b.GetTracks())
tr = []
for t in ALL:
    if type(t).__name__ == 'PCB_VIA':
        q = t.GetPosition(); tr.append((tomm(q.x), tomm(q.y), tomm(q.x), tomm(q.y), 0.4))
    elif type(t).__name__ == 'PCB_ARC':
        bb = t.GetBoundingBox(); tr.append((tomm(bb.GetX()), tomm(bb.GetY()), tomm(bb.GetRight()), tomm(bb.GetBottom()), 0.5))
    else:
        s, e = t.GetStart(), t.GetEnd(); tr.append((tomm(s.x), tomm(s.y), tomm(e.x), tomm(e.y), tomm(t.GetWidth()) / 2))
fps = list(b.GetFootprints())
def sd(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    u = 0 if L == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L))
    return math.hypot(px - (ax + u * dx), py - (ay + u * dy))
bb = b.GetBoardEdgesBoundingBox()
X0, X1, Y0, Y1 = [tomm(v) for v in (bb.GetX(), bb.GetRight(), bb.GetY(), bb.GetBottom())]
def free(x, y, placed):
    if x < X0 + 5 or x > X1 - 5 or y < Y0 + 5 or y > Y1 - 4:
        return False
    for (ax, ay, bx, by, hw) in tr:
        if sd(x, y, ax, ay, bx, by) < 1.6 + hw + 1.0:
            return False
    for f in fps:
        o = f.GetBoundingBox(False)
        if tomm(o.GetRight()) > x - 5.5 and tomm(o.GetX()) < x + 5.5 and tomm(o.GetBottom()) > y - 5.5 and tomm(o.GetY()) < y + 5.5:
            return False
    # hors de l'emprise de la Nucleo (vis par le dessus) et loin des autres trous
    if 22 < x < 110 and 25 < y < 100:
        return False
    for (px, py) in placed:
        if math.hypot(px - x, py - y) < 25:
            return False
    return True
H4 = b.FindFootprintByReference('H4')
placed = [(tomm(b.FindFootprintByReference(r).GetPosition().x), tomm(b.FindFootprintByReference(r).GetPosition().y)) for r in ('H4', 'H5', 'H6', 'H7')]
new_pos = []
anchors = [(35, 108), (100, 112), (150, 110), (60, 150), (200, 150), (240, 150)]
for k, (ax, ay) in enumerate(anchors):
    best = None
    for dx in range(-45, 46):
        for dy in range(-30, 31):
            x, y = ax + dx, ay + dy
            d = math.hypot(dx, dy)
            if (best is None or d < best[0]) and free(x, y, placed):
                best = (d, x, y)
    if not best:
        print('aucun emplacement libre pres de', anchors[k]); continue
    f = pcbnew.Cast_to_FOOTPRINT(H4.Duplicate(False))
    f.SetReference('H%d' % (8 + k))
    f.SetPosition(pcbnew.VECTOR2I(mm(best[1]), mm(best[2])))
    b.Add(f)
    placed.append((best[1], best[2]))
    new_pos.append((best[1], best[2]))
    print('H%d' % (8 + k), 'M3 a (%d ; %d)' % (best[1], best[2]), '(ecart au point d appui voulu : %.0f mm)' % best[0])
zones = {}
for (x, y) in new_pos:
    a = pcbnew.BOX2I(pcbnew.VECTOR2I(mm(x - 6), mm(y - 6)), pcbnew.VECTOR2I(mm(12), mm(12)))
    for z in b.Zones():
        if z.GetBoundingBox().Intersects(a):
            zones[z.m_Uuid.AsString()] = z
pcbnew.ZONE_FILLER(b).Fill(list(zones.values()))
pcbnew.SaveBoard(dst, b)
print('ok ->', dst)
