"""Bord sud de la carte ramene de y = 147,05 a y = 140,04 mm (= origine de J25 a 137,5 + 2,54 mm : le SMA a bord de carte doit etre a ras du bord).

Ce que fait le script (composants et contour uniquement, AUCUNE piste ni via deplaces) :
 1. contour (Edge.Cuts) : ligne du bas et ligne de gauche ramenees a 140,04 ; ligne de l'est remise de y = 24,26 a 140,04 (elle etait decalee de 8,46 mm vers le sud : 32,72 -> 155,51 ;
    le contour n'etait ni ferme ni au bon endroit) ;
 2. trous H8 et H10 supprimes (demande de l'utilisateur) ;
 3. trous H11, H12, H13 : remontes au plus pres de leur place actuelle, a l'ecart des pieces et des pistes, bague a au moins 1 mm du nouveau bord ;
 4. J29 (jack 12 V) : remonte pour que ses pastilles finissent a 1 mm du nouveau bord (son corps depasse du bord) ;
 5. plans de la couche 3 (In2.Cu) et plan GND de la face B : bas ramene au nouveau bord ; tout est re-rempli.
Usage (racine du projet, KiCad FERME) : kicad python hardware/tools/bord_sud_140_20261123.py <pcb_entree> <pcb_sortie>
"""
import math
import sys
import pcbnew

src, dst = sys.argv[1], sys.argv[2]
mm, tomm = pcbnew.FromMM, pcbnew.ToMM
b = pcbnew.LoadBoard(src)
EDGE = 140.04
OLD = 147.05
V = pcbnew.VECTOR2I

# ---- 1. contour
for d in b.GetDrawings():
    if d.GetLayer() != pcbnew.Edge_Cuts:
        continue
    s, e = d.GetStart(), d.GetEnd()
    sx, sy, ex, ey = tomm(s.x), tomm(s.y), tomm(e.x), tomm(e.y)
    if abs(sy - OLD) < 0.05 and abs(ey - OLD) < 0.05:        # ligne du bas
        d.SetStart(V(s.x, mm(EDGE))); d.SetEnd(V(e.x, mm(EDGE)))
    elif abs(sx - ex) < 0.05 and abs(sx - 21.0) < 0.1:       # ligne de gauche (y de 147,05 a 24,26)
        d.SetStart(V(s.x, mm(EDGE) if abs(sy - OLD) < 0.05 else s.y)); d.SetEnd(V(e.x, mm(EDGE) if abs(ey - OLD) < 0.05 else e.y))
    elif abs(sx - ex) < 0.05 and abs(sx - 269.0) < 0.1:      # ligne de l'est, decalee
        top = mm(24.26)
        d.SetStart(V(s.x, top)); d.SetEnd(V(e.x, mm(EDGE)))
bb = b.GetBoardEdgesBoundingBox()
print('contour :', [round(tomm(v), 2) for v in (bb.GetX(), bb.GetY(), bb.GetRight(), bb.GetBottom())])

# ---- 2. trous supprimes
for r in ('H8', 'H10'):
    f = b.FindFootprintByReference(r)
    if f is not None:
        b.Remove(f)
        print(r, 'supprime')

# ---- obstacles
def seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))
trk = []
for t in b.GetTracks():
    if type(t).__name__ == 'PCB_VIA':
        p = t.GetPosition(); trk.append((tomm(p.x), tomm(p.y), tomm(p.x), tomm(p.y), tomm(t.GetWidth()) / 2))
    elif type(t).__name__ == 'PCB_ARC':
        bx = t.GetBoundingBox(); trk.append((tomm(bx.GetX()), tomm(bx.GetY()), tomm(bx.GetRight()), tomm(bx.GetBottom()), 0.5))
    else:
        s_, e_ = t.GetStart(), t.GetEnd(); trk.append((tomm(s_.x), tomm(s_.y), tomm(e_.x), tomm(e_.y), tomm(t.GetWidth()) / 2))

def other_boxes(skip):
    out = []
    for f in b.GetFootprints():
        if f.GetReference() in skip:
            continue
        q = f.GetBoundingBox(False)
        out.append((tomm(q.GetX()), tomm(q.GetY()), tomm(q.GetRight()), tomm(q.GetBottom()), f.GetReference()))
    return out

# ---- 3. trous H11, H12, H13
RING = 3.5     # demi-cote de l'empreinte (boite de 7 mm)
PADR = 3.0     # rayon du cuivre de la bague
placed = []
for ref in ('H11', 'H12', 'H13'):
    f = b.FindFootprintByReference(ref)
    p = f.GetPosition(); x0, y0 = tomm(p.x), tomm(p.y)
    if ref == 'H12':   # H8 et H10 supprimes : on recentre H12 entre H9 (x = 100) et H13 (x = 240) pour garder un appui au milieu du bord sud
        x0, y0 = 170.0, 138.0
    boxes = other_boxes({ref}) + [(a - RING, c - RING, d + RING, e + RING, 'autre trou') for (a, c, d, e) in placed]
    best = None
    for iy in range(int(100 * 2), int((EDGE - 1 - PADR) * 2) + 1):
        cy = iy / 2
        for ix in range(int((x0 - 45) * 2), int((x0 + 45) * 2) + 1):
            cx = ix / 2
            d = math.hypot(cx - x0, cy - y0)
            if best is not None and d >= best[0]:
                continue
            if cx - PADR < 21.0 + 1 or cx + PADR > 269.0 - 1:
                continue
            if any(bx2 > cx - RING - 0.5 and bx1 < cx + RING + 0.5 and by2 > cy - RING - 0.5 and by1 < cy + RING + 0.5 for (bx1, by1, bx2, by2, _) in boxes):
                continue
            if any(seg_dist(cx, cy, ax, ay, bx_, by_) < PADR + 0.3 + hw for (ax, ay, bx_, by_, hw) in trk):
                continue
            best = (d, cx, cy)
    assert best, 'aucun emplacement pour ' + ref
    d, cx, cy = best
    f.SetPosition(V(mm(cx), mm(cy)))
    placed.append((cx, cy, cx, cy))
    print(ref, 'de (%.1f ; %.1f) a (%.1f ; %.1f), deplacement %.1f mm' % (x0, y0, cx, cy, d))

# ---- 4. J29
j = b.FindFootprintByReference('J29')
pads_bottom = max(tomm(q.GetBoundingBox().GetBottom()) for q in j.Pads())
dy = (EDGE - 1.0) - pads_bottom
p = j.GetPosition()
j.SetPosition(V(p.x, p.y + mm(dy)))
print('J29 : pastilles a', round(pads_bottom, 1), '-> ', round(pads_bottom + dy, 1), '; origine', round(tomm(p.y), 1), '->', round(tomm(p.y) + dy, 1))

# ---- 5. plans
changed = []
IN2 = b.GetLayerID('In2.Cu')
for z in b.Zones():
    if z.GetIsRuleArea():
        continue
    o = z.Outline()
    for oi in range(o.OutlineCount()):
        ch = o.Outline(oi)
        for i in range(ch.PointCount()):
            pt = ch.CPoint(i)
            y = tomm(pt.y)
            if z.GetLayer() == IN2 and abs(y - 146.2) < 0.05:
                ch.SetPoint(i, V(pt.x, mm(EDGE - 0.9)))
                changed.append(z)
            elif z.GetLayer() == pcbnew.B_Cu and z.GetNetname() == 'GND' and abs(y - 149.2) < 0.15:
                ch.SetPoint(i, V(pt.x, mm(EDGE + 2.1)))
                changed.append(z)
print('zones dont le bas a ete ramene :', len({z.m_Uuid.AsString() for z in changed}))
pcbnew.ZONE_FILLER(b).Fill(list(b.Zones()))
pcbnew.SaveBoard(dst, b)
print('ok ->', dst)
