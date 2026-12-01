"""Couche 3 (In2.Cu) : prolonge vers le sud les contours des plans +5V et +3.3V, restes a l'ancien bord de carte (y = 131,6 mm) apres l'extension de la carte.

Nouveau bas des plans : 146,2 mm (bord de carte 147,075 mm moins le retrait de 0,9 mm des autres bords).
- +5V ouest (x 21,9 a 86)           : le bas passe de 131,6 a 146,2 ;
- +3.3V, bloc central (x 86,3 a 117,7) : idem (via +3.3V a (112,5 ; 133)) ;
- +5V, bloc x 118 a 150             : devient un L qui longe le sud jusqu'a x = 268,1 (vias +5V a x = 174, 192, 202, 224), avec une languette de 5 mm de large vers le nord (x 219-224) qui rejoint la piste +5V de la couche 3 laissee en l'air a (220,5 ; 131,05).
Seuls les contours et le remplissage des zones changent : aucune piste, aucun via, aucune pastille n'est touche.
Usage (racine du projet, KiCad FERME) : kicad python hardware/tools/zones_in2_sud_20261123.py <pcb_entree> <pcb_sortie>
"""
import sys
import pcbnew

src, dst = sys.argv[1], sys.argv[2]
mm, tomm = pcbnew.FromMM, pcbnew.ToMM
b = pcbnew.LoadBoard(src)
OLD, NEW = 131.6, 146.2
IN2 = b.GetLayerID('In2.Cu')
changed = []
for z in b.Zones():
    if z.GetIsRuleArea() or z.GetLayer() != IN2:
        continue
    o = z.Outline()
    if o.OutlineCount() != 1:
        continue
    ch = o.Outline(0)
    pts = [(tomm(ch.CPoint(i).x), tomm(ch.CPoint(i).y)) for i in range(ch.PointCount())]
    net = z.GetNetname()
    if net == '+5V' and len(pts) == 4 and abs(max(p[1] for p in pts) - OLD) < 0.05 and abs(min(p[0] for p in pts) - 118.0) < 0.05:
        # bloc B : rectangle (118,104)-(150,131,6) -> L le long du sud
        ch.Clear()
        for (x, y) in [(118.0, 104.0), (150.0, 104.0), (150.0, OLD), (219.0, OLD), (219.0, 129.0), (224.0, 129.0), (224.0, OLD), (268.1, OLD), (268.1, NEW), (118.0, NEW)]:   # languette x 219-224 jusqu'a y = 129 : la piste +5V de la couche 3 y finit en (220,5 ; 131,05)
            ch.Append(mm(x), mm(y))
        ch.SetClosed(True)
        changed.append(z)
        print('+5V bloc 118-150 : L jusqu a x = 268,1')
        continue
    n = 0
    for i, (x, y) in enumerate(pts):
        if abs(y - OLD) < 0.05 and ((net == '+5V' and x < 90) or (net == '+3.3V' and 86 <= x <= 118)):
            ch.SetPoint(i, pcbnew.VECTOR2I(mm(x), mm(NEW)))
            n += 1
    if n:
        changed.append(z)
        print(net, ':', n, 'sommets du bas deplaces de', OLD, 'a', NEW)
assert len(changed) == 3, len(changed)
for z in changed:
    z.HatchBorder()
pcbnew.ZONE_FILLER(b).Fill(changed)
pcbnew.SaveBoard(dst, b)
print('ok ->', dst)
