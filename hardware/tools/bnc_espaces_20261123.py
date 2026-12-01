"""Les 5 BNC du bord nord (J6, J7, J22, J21, J23) : plus d'espace entre elles, groupees par paires. Deplacement de composants uniquement, aucun routage.

Nouvelles positions (x, y = 33,23 inchange) : J6 171,5 et J7 191,6 (paire TX GATE IN / OUT) ; J22 217,4 et J21 237,5 (paire TO TRANSDUCER / FROM AMPLI) ; J23 261,3 seule (DUMMY LOAD).
Ecarts entre boitiers : 4,9 | 10,7 | 4,9 | 8,7 mm (avant : 13,0 | 3,1 | 2,4 | 9,2). Le trou H4 (x 246,5 a 253,5) interdit tout centre entre 238 et 253 ; J9 interdit x < 171 pour J6.
Le petit groupe logique de la gate (U27, R35, R36, R37, R38, C65) occupait la place de J7 : il est decale de (-11,6 ; +9,8) mm vers un emplacement libre sous J6.
Usage (racine du projet, KiCad FERME) : kicad python hardware/tools/bnc_espaces_20261123.py <pcb_entree> <pcb_sortie>
"""
import sys
import pcbnew

src, dst = sys.argv[1], sys.argv[2]
mm = pcbnew.FromMM
b = pcbnew.LoadBoard(src)
POS = {'J6': 171.5, 'J7': 191.6, 'J22': 217.4, 'J21': 237.5, 'J23': 261.3}
CLUSTER = ('U27', 'R35', 'R36', 'R37', 'R38', 'C65')
DX, DY = -11.6, 9.8
for r in CLUSTER:
    f = b.FindFootprintByReference(r)
    p = f.GetPosition()
    f.SetPosition(pcbnew.VECTOR2I(p.x + mm(DX), p.y + mm(DY)))
for r, x in POS.items():
    f = b.FindFootprintByReference(r)
    old = pcbnew.ToMM(f.GetPosition().x)
    f.SetPosition(pcbnew.VECTOR2I(mm(x), f.GetPosition().y))
    print(r, round(old, 2), '->', x)
xs = sorted(POS.values())
print('ecarts entre boitiers de BNC (mm) :', [round(xs[i + 1] - xs[i] - 15.1, 1) for i in range(4)])
area = pcbnew.BOX2I(pcbnew.VECTOR2I(mm(150), mm(14)), pcbnew.VECTOR2I(mm(125), mm(45)))
pcbnew.ZONE_FILLER(b).Fill([z for z in b.Zones() if z.GetBoundingBox().Intersects(area)])
pcbnew.SaveBoard(dst, b)
print('ok ->', dst)
