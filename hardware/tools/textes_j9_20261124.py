"""Textes de serigraphie au-dessus de J9 (barrette 2x10, tournee de 90 degres : les broches impaires en bas, les paires, toutes GND, en haut) :
un texte vertical par colonne avec le numero et le nom de la broche impaire (1:WD, 3:Out, 5:RESERVED_RESET, 7:NC, 9:CONFIG_VALID, 11:NC, 13:WD_OK_MON, 15:NC, 17:NC, 19:Blanking_MON),
et une ligne 'pins 2,4...20 : GND'.
Usage (racine du projet, KiCad FERME) : kicad python hardware/tools/textes_j9_20261124.py <pcb_entree> <pcb_sortie>
"""
import sys
import pcbnew

src, dst = sys.argv[1:3]
mm, tomm = pcbnew.FromMM, pcbnew.ToMM
V = pcbnew.VECTOR2I
b = pcbnew.LoadBoard(src)
j = b.FindFootprintByReference('J9')
pads = {p.GetNumber(): p for p in j.Pads()}
names = {'1': 'WD', '3': 'Out', '5': 'RESERVED_RESET', '7': 'NC', '9': 'CONFIG_VALID', '11': 'NC', '13': 'WD_OK_MON', '15': 'NC', '17': 'NC', '19': 'Blanking_MON'}
top_y = min(tomm(p.GetPosition().y) for p in j.Pads())          # rangee du haut (broches paires)
fb = j.GetBoundingBox(False)
y_start = tomm(fb.GetY()) - 0.6                                  # sous le texte, au-dessus du contour de J9
print('J9 : rangee haute y = %.2f ; haut du contour y = %.2f' % (top_y, tomm(fb.GetY())))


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
items = list(names.items()) + [('2', 'GND')]
for num, nom in items:
    x = tomm(pads[num].GetPosition().x)
    if num == '2':
        x -= 2.54                       # texte 'GND' a gauche de la premiere colonne : toutes les broches paires (2 a 20) sont a la masse
    shifts = (0.0, -0.9, -1.1, 0.9) if num in ('5', '7') else (0.0,)      # un via est juste au-dessus de ces colonnes
    alts = [nom, 'RSVD_RESET', 'RSVD_RST'] if num == '5' else [nom]      # nom abrege si la colonne est trop courte
    for size, dx, nom_ in [(sz, d, a) for a in alts for d in shifts for sz in (0.8,)]:
        x_ = x + dx
        t = pcbnew.PCB_TEXT(b)
        t.SetLayer(pcbnew.F_SilkS)
        t.SetText('2,4..20:GND' if num == '2' else '%s:%s' % (num, nom_))
        t.SetTextSize(V(mm(size), mm(size)))
        t.SetTextThickness(mm(0.13))
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER)
        t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
        t.SetTextAngleDegrees(90)
        t.SetPosition(V(mm(x_), mm(y_start - 10)))
        q = box(t)
        length = q[3] - q[1]
        t.SetPosition(V(mm(x_), mm(y_start - length / 2)))
        nb = box(t)
        if nb[1] > 25.0 and not any(hits(nb, o) for o in obs + placed):
            b.Add(t)
            placed.append(nb)
            print('broche', num, nom, ': taille %.1f, x = %.2f, y de %.1f a %.1f' % (size, x_, nb[1], nb[3]))
            break
    else:
        print('broche', num, nom, ': AUCUNE PLACE')
pcbnew.SaveBoard(dst, b)
print('ok ->', dst)
