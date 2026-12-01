"""Signature en serigraphie (F.SilkS) dans le bas de la carte, a l'endroit libre le plus bas et le plus a gauche :
  tFUS safety Board / REV 1.0 - 2026 / Designed by S. Ogulluk / Martinos Center
Usage (racine du projet, KiCad FERME pour ecrire dans le vrai fichier) : kicad python hardware/tools/signature_20261124.py <pcb_entree> <pcb_sortie> [F|B] [taille mm]
"""
import sys
import pcbnew

src, dst = sys.argv[1:3]
mm, tomm = pcbnew.FromMM, pcbnew.ToMM
V = pcbnew.VECTOR2I
b = pcbnew.LoadBoard(src)
LINES = ['tFUS safety Board', 'REV 1.0 - 2026', 'Designed by S. Ogulluk', 'Martinos Center']
THK = 0.15
LAYER = pcbnew.F_SilkS if (len(sys.argv) < 4 or sys.argv[3] == 'F') else pcbnew.B_SilkS
SIZE = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
W = max(len(l) for l in LINES) * 0.62 * SIZE + 1.2       # largeur estimee du texte
H = len(LINES) * SIZE * 1.5 + 0.6


def box(o, pad=0.0):
    q = o.GetBoundingBox()
    return (tomm(q.GetX()) - pad, tomm(q.GetY()) - pad, tomm(q.GetRight()) + pad, tomm(q.GetBottom()) + pad)


obs = []
for f in b.GetFootprints():
    for p in f.Pads():
        obs.append(box(p, 0.35))
    for g in f.GraphicalItems():
        if g.GetLayer() == LAYER:
            obs.append(box(g, 0.9))
    for fld in (f.Reference(), f.Value()):
        if fld.IsVisible() and fld.GetLayer() == LAYER:
            obs.append(box(fld, 0.9))
for d in b.GetDrawings():
    if d.GetLayer() == LAYER:
        obs.append(box(d, 0.9))
for t in b.GetTracks():
    if type(t).__name__ == 'PCB_VIA':
        obs.append(box(t, 0.35))
edge = [d for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]
ex0 = min(box(d)[0] for d in edge); ey0 = min(box(d)[1] for d in edge); ex1 = max(box(d)[2] for d in edge); ey1 = max(box(d)[3] for d in edge)
print('contour de la carte : x %.1f a %.1f, y %.1f a %.1f' % (ex0, ex1, ey0, ey1))


def free(x0, y0):
    x1, y1 = x0 + W, y0 + H
    return not any(o[2] > x0 and o[0] < x1 and o[3] > y0 and o[1] < y1 for o in obs)


best = None
y = ey1 - 1.5 - H
while y > ey1 - 45 and best is None:
    x = ex0 + 1.5
    while x < ex1 - 1.5 - W:
        if free(x, y):
            best = (x, y)
            break
        x += 0.5
    y -= 0.5
if not best:
    sys.exit('AUCUNE PLACE')
x0, y0 = best
print('signature placee : x %.1f a %.1f, y %.1f a %.1f' % (x0, x0 + W, y0, y0 + H))
t = pcbnew.PCB_TEXT(b)
t.SetLayer(LAYER)
if LAYER == pcbnew.B_SilkS:
    t.SetMirrored(True)
t.SetText('\n'.join(LINES))
t.SetTextSize(V(mm(SIZE), mm(SIZE)))
t.SetTextThickness(mm(THK))
t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_TOP)
t.SetLineSpacing(1.3)
t.SetPosition(V(mm(x0), mm(y0 + 0.3)))
b.Add(t)
q = box(t)
print('boite du texte : x %.1f a %.1f, y %.1f a %.1f' % q)
pcbnew.SaveBoard(dst, b)
print('ok ->', dst)
