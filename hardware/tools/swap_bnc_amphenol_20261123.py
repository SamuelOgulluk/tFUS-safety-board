"""Les 6 BNC (J6, J7, J21, J22, J23 au nord ; J24 a l'ouest) : TE 1-1478035-0 (obsolete) -> Amphenol RF B6252HB-NPP3G-50 (coude, 50 ohm, basse hauteur 13,1 mm).

Empreinte KiCad : Connector_Coaxial:BNC_Amphenol_B6252HB-NPP3G-50_Horizontal. Broche 1 (ame) a l'origine, canon vers -y (rotation 0) : le canon
sort de 33,5 mm devant la broche d'ame (modele 3D : y de -2,1 a 33,5). Les positions sont donnees par la broche d'ame.
Composants deplaces uniquement ; AUCUN routage : les anciennes pistes ne sont pas touchees (elles resteront a refaire a la main).
Usage (racine du projet, KiCad FERME) :
  kicad python hardware/tools/swap_bnc_amphenol_20261123.py <pcb_entree> <pcb_sortie> <depassement_nord_mm> <depassement_ouest_mm>
Le depassement est la longueur de canon qui sort du bord de carte (l'ancien TE : 8,4 mm).
"""
import sys
import pcbnew

src, dst = sys.argv[1], sys.argv[2]
OH_N, OH_W = float(sys.argv[3]), float(sys.argv[4])
LIB, NAME = 'Connector_Coaxial', 'BNC_Amphenol_B6252HB-NPP3G-50_Horizontal'
BARREL = 33.48          # distance broche d'ame -> bout du canon (modele 3D)
mm = pcbnew.FromMM
tomm = pcbnew.ToMM
b = pcbnew.LoadBoard(src)
box = b.GetBoardEdgesBoundingBox()
x0, y0 = tomm(box.GetX()), tomm(box.GetY())
print('bord ouest x =', x0, ' bord nord y =', y0)
NORTH = ('J6', 'J7', 'J21', 'J22', 'J23')
areas = []
for ref in NORTH + ('J24',):
    old = b.FindFootprintByReference(ref)
    assert old is not None and old.GetFPIDAsString() == 'Connector_Coaxial:BNC_TEConnectivity_1478035_Horizontal', (ref, old.GetFPIDAsString())
    rot = old.GetOrientationDegrees()
    pos = [p for p in old.Pads() if p.GetNumber() == '1'][0].GetPosition()   # broche d'ame de l'ancien (au centre du TE)
    nets = {p.GetNumber(): p.GetNet() for p in old.Pads() if p.GetNumber()}
    if ref in NORTH:
        x, y = tomm(pos.x), y0 - OH_N + BARREL
    else:
        x, y = x0 - OH_W + BARREL, tomm(pos.y)
    new = pcbnew.FootprintLoad('C:/Program Files/KiCad/10.0/share/kicad/footprints/%s.pretty' % LIB, NAME)
    assert new is not None
    new.SetFPID(pcbnew.LIB_ID(LIB, NAME))
    new.SetOrientationDegrees(rot)
    new.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    new.SetReference(ref)
    new.SetValue(old.GetValue())
    new.SetPath(old.GetPath())
    new.SetLayer(old.GetLayer())
    for f in old.GetFields():
        if f.GetName() not in ('Reference', 'Value', 'Datasheet', 'Description'):
            new.SetField(f.GetName(), f.GetText())
            new.GetField(f.GetName()).SetVisible(False)
    for p in new.Pads():
        p.SetNet(nets[p.GetNumber()])
    for t_new, t_old in ((new.Reference(), old.Reference()), (new.Value(), old.Value())):
        t_new.SetVisible(t_old.IsVisible())
    b.Remove(old)
    b.Add(new)
    print(ref, 'rot', rot, ': (%.2f, %.2f) -> (%.2f, %.2f)' % (tomm(pos.x), tomm(pos.y), x, y))
    areas.append(pcbnew.BOX2I(pcbnew.VECTOR2I(mm(x - 12), mm(y - 12)), pcbnew.VECTOR2I(mm(24), mm(24))))
zones = {}
for a in areas:
    for z in b.Zones():
        if z.GetBoundingBox().Intersects(a):
            zones[z.m_Uuid.AsString()] = z
pcbnew.ZONE_FILLER(b).Fill(list(zones.values()))
pcbnew.SaveBoard(dst, b)
print('ok ->', dst)
