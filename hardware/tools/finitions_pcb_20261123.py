"""Dernieres retouches du PCB (avertissements restants du DRC) :
 1. supprime le reste de piste GAIN_J2_REQ de 0,47 mm, un bout libre, en (33,2 ; 112,3) ;
 2. supprime le via CLEAR_N pose dans la pastille traversante J20.8 en (177,0 ; 79,5) (la pastille traversante relie deja toutes les couches) ;
 3. deplace le texte '1:AUX18 (dr.)' de J19 qui chevauche un trait de serigraphie ;
 4. J27, J28, J29 : les traits de serigraphie qui depassent du bord de carte sont supprimes (hors bord) ou raccourcis (a cheval sur le bord).
Usage (racine du projet, KiCad FERME) : kicad python hardware/tools/finitions_pcb_20261123.py <pcb_entree> <pcb_sortie>
"""
import math
import sys
import pcbnew

src, dst = sys.argv[1], sys.argv[2]
mm, tomm = pcbnew.FromMM, pcbnew.ToMM
V = pcbnew.VECTOR2I
b = pcbnew.LoadBoard(src)
EDGE = 140.04
DY_TEXTE = float(sys.argv[3]) if len(sys.argv) > 3 else -2.5

TO_REMOVE = []
SILK_REMOVE = []
zs = [z for z in b.Zones() if not z.GetIsRuleArea()]
# 1. reste de piste
for t in list(b.GetTracks()):
    if type(t).__name__ != 'PCB_VIA' and t.GetNetname() == 'GAIN_J2_REQ' and t.GetLayer() == pcbnew.F_Cu:
        s, e = t.GetStart(), t.GetEnd()
        if math.hypot(tomm(s.x) - tomm(e.x), tomm(s.y) - tomm(e.y)) < 1.0 and abs(tomm(s.x) - 33.2) < 0.5 and abs(tomm(s.y) - 112.3) < 0.5:
            TO_REMOVE.append(t)
            print('piste GAIN_J2_REQ a supprimer : %.4f mm' % math.hypot(tomm(s.x) - tomm(e.x), tomm(s.y) - tomm(e.y)))

# 2. via dans la pastille J20.8
j20 = b.FindFootprintByReference('J20')
pad8 = [p for p in j20.Pads() if p.GetNumber() == '8'][0]
px, py = pad8.GetPosition().x, pad8.GetPosition().y
for t in list(b.GetTracks()):
    if type(t).__name__ == 'PCB_VIA' and t.GetNetname() == 'CLEAR_N' and abs(t.GetPosition().x - px) < mm(0.05) and abs(t.GetPosition().y - py) < mm(0.05):
        TO_REMOVE.append(t)
        print('via CLEAR_N a supprimer en (%.1f ; %.1f)' % (tomm(px), tomm(py)))

# 3. texte de J19
for d in b.GetDrawings():
    if d.GetClass() == 'PCB_TEXT' and d.GetText().startswith('1:AUX18'):
        p = d.GetPosition()
        print('texte', repr(d.GetText()), '(%.1f ; %.1f) rot %d' % (tomm(p.x), tomm(p.y), d.GetTextAngleDegrees()))
        J19 = b.FindFootprintByReference('J19')
        # essais : decalages en x (le texte est vertical) jusqu'a ce qu'il ne touche plus aucun trait de J19
        def free_here():
            q = d.GetBoundingBox()
            a = (tomm(q.GetX()), tomm(q.GetY()), tomm(q.GetRight()), tomm(q.GetBottom()))
            for f in b.GetFootprints():
                for g in f.GraphicalItems():
                    if g.GetLayer() == pcbnew.F_SilkS:
                        c = g.GetBoundingBox()
                        cb = (tomm(c.GetX()), tomm(c.GetY()), tomm(c.GetRight()), tomm(c.GetBottom()))
                        if a[2] > cb[0] and a[0] < cb[2] and a[3] > cb[1] and a[1] < cb[3]:
                            return False
                for pad in f.Pads():
                    c = pad.GetBoundingBox()
                    cb = (tomm(c.GetX()), tomm(c.GetY()), tomm(c.GetRight()), tomm(c.GetBottom()))
                    if a[2] > cb[0] and a[0] < cb[2] and a[3] > cb[1] and a[1] < cb[3]:
                        return False
            for o in b.GetDrawings():
                if o is not d and o.GetLayer() == pcbnew.F_SilkS:
                    c = o.GetBoundingBox()
                    cb = (tomm(c.GetX()), tomm(c.GetY()), tomm(c.GetRight()), tomm(c.GetBottom()))
                    if a[2] > cb[0] and a[0] < cb[2] and a[3] > cb[1] and a[1] < cb[3]:
                        return False
            return True
        done = True
        pass
        q = d.GetPosition()
        print('   ->', '(%.1f ; %.1f)' % (tomm(q.x), tomm(q.y)), 'libre' if done else 'AUCUNE PLACE')

# 3b. les trois textes verticaux de J19 (1:AUX18, 2:SHUT19, 3:GND21) passent a 0,8 mm de haut et sont recentres en x (190,0 / 188,8 / 187,6) :
#     le trait vertical du contour de J19 (x = 190,8) traversait '1:AUX18', et U4 est a gauche
for d in b.GetDrawings():
    if d.GetClass() == 'PCB_TEXT':
        for pref, x in (('1:AUX18', 190.0), ('2:SHUT19', 188.8), ('3:GND21', 187.6)):
            if d.GetText().startswith(pref):
                q = d.GetPosition()
                d.SetTextSize(V(mm(0.8), mm(0.8)))
                d.SetTextThickness(mm(0.12))
                d.SetPosition(V(mm(x), q.y))
                print('texte', repr(d.GetText()), 'x = %.1f, hauteur 0,8 mm' % x)

# 4. serigraphie hors bord de J27, J28, J29
for ref in ('J27', 'J28', 'J29'):
    f = b.FindFootprintByReference(ref)
    gone, cut = 0, 0
    for g in list(f.GraphicalItems()):
        if g.GetLayer() != pcbnew.F_SilkS or g.GetClass() != 'PCB_SHAPE' or g.GetShape() != pcbnew.SHAPE_T_SEGMENT:
            continue
        s, e = g.GetStart(), g.GetEnd()
        ys, ye = tomm(s.y), tomm(e.y)
        lim = EDGE - 0.25
        if ys > lim and ye > lim:
            SILK_REMOVE.append((f, g)); gone += 1
        elif ys > lim or ye > lim:
            # raccourcit l'extremite qui depasse, a y = lim
            far, near = (s, e) if ys > ye else (e, s)
            fy, ny = tomm(far.y), tomm(near.y)
            t_ = (lim - ny) / (fy - ny)
            nx = tomm(near.x) + (tomm(far.x) - tomm(near.x)) * t_
            if far is s:
                g.SetStart(V(mm(nx), mm(lim)))
            else:
                g.SetEnd(V(mm(nx), mm(lim)))
            cut += 1
    print(ref, ': traits de serigraphie supprimes', gone, ', raccourcis', cut)

for t in TO_REMOVE:
    b.Remove(t)
for (f, g) in SILK_REMOVE:
    f.Remove(g)
pcbnew.ZONE_FILLER(b).Fill(zs)
pcbnew.SaveBoard(dst, b)
print('ok ->', dst)
