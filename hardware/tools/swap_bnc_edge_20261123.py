"""J21 et J23 (BNC Amphenol verticales au milieu de la carte) -> meme modele que J6/J7/J22/J24 (TE 1478035 horizontal), en bord de carte.

J21 (depuis l'ampli) : bord du haut, x = 237,0 ; J23 (charge fictive) : bord du haut, x = 261,3 (y = 33,2 comme J6/J7/J22 : le corps depasse du bord).
Les pistes existantes ne sont pas touchees : les liaisons restent a router a la main (chevelu RF_AMP_IN, DUM_LOAD, GND).
Usage (racine du projet, KiCad ferme) : kicad python hardware/tools/swap_bnc_edge_20261123.py <pcb_entree> <pcb_sortie>
"""
import sys
import pcbnew

src, dst = sys.argv[1], sys.argv[2]
LIB, NAME = 'Connector_Coaxial', 'BNC_TEConnectivity_1478035_Horizontal'
PLAN = {'J21': (237.0, 33.2), 'J23': (261.3, 33.2)}
mm = pcbnew.FromMM
b = pcbnew.LoadBoard(src)
areas = []
for ref, (x, y) in PLAN.items():
    old = b.FindFootprintByReference(ref)
    assert old is not None and old.GetFPIDAsString() == 'Connector_Coaxial:BNC_Amphenol_031-5539_Vertical', old.GetFPIDAsString()
    nets = {p.GetNumber(): p.GetNet() for p in old.Pads() if p.GetNumber()}
    new = pcbnew.FootprintLoad('C:/Program Files/KiCad/10.0/share/kicad/footprints/%s.pretty' % LIB, NAME)
    new.SetFPID(pcbnew.LIB_ID(LIB, NAME))
    new.SetOrientationDegrees(0)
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
    areas.append(pcbnew.BOX2I(pcbnew.VECTOR2I(mm(x - 9), mm(y - 9)), pcbnew.VECTOR2I(mm(18), mm(18))))
    print(ref, '->', (x, y))
zones = {}
for a in areas:
    for z in b.Zones():
        if z.GetBoundingBox().Intersects(a):
            zones[z.m_Uuid.AsString()] = z
pcbnew.ZONE_FILLER(b).Fill(list(zones.values()))
pcbnew.SaveBoard(dst, b)
print('ok ->', dst)
