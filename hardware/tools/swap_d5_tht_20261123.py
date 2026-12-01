"""D5 (diode DNP du retard Blanking -> SER_CMD) : empreinte CMS SOD-323 -> diode axiale traversante montee verticalement.

Empreinte : Diode_THT:D_DO-35_SOD27_P2.54mm_Vertical_CathodeUp (pas de 2,54 mm). La pastille 1 (cathode, net Blanking) ne bouge pas ;
la pastille 2 (anode) passe a 2,54 mm de la pastille 1 dans la meme direction que l'ancienne, et une piste courte la rattache a l'ancien depart de piste.
Le composant garde sa reference, sa valeur, son attribut DNP et son lien avec le symbole du schema.
Usage (racine du projet, KiCad ferme) : kicad python hardware/tools/swap_d5_tht_20261123.py <pcb_entree> <pcb_sortie>
"""
import sys
import pcbnew

src, dst = sys.argv[1], sys.argv[2]
REF = 'D5'
LIB, NAME = 'Diode_THT', 'D_DO-35_SOD27_P2.54mm_Vertical_CathodeUp'
mm = pcbnew.FromMM

b = pcbnew.LoadBoard(src)
old = b.FindFootprintByReference(REF)
assert old is not None and old.GetFPIDAsString() == 'Diode_SMD:D_SOD-323', old.GetFPIDAsString()
pads = {p.GetNumber(): p for p in old.Pads()}
p1, p2 = pads['1'].GetPosition(), pads['2'].GetPosition()
nets = {n: p.GetNet() for n, p in pads.items()}
dnp, layer, rot = old.IsDNP(), old.GetLayer(), old.GetOrientationDegrees()

new = pcbnew.FootprintLoad('C:/Program Files/KiCad/10.0/share/kicad/footprints/%s.pretty' % LIB, NAME)
assert new is not None
local = {p.GetNumber(): p.GetPosition() for p in new.Pads()}
print('pastilles locales', {k: (pcbnew.ToMM(v.x), pcbnew.ToMM(v.y)) for k, v in local.items()})
new.SetFPID(pcbnew.LIB_ID(LIB, NAME))
new.SetOrientationDegrees(rot)
new.SetPosition(p1 - pcbnew.VECTOR2I(0, 0))
# on place le footprint pour que la pastille 1 reste en p1
cur1 = [p for p in new.Pads() if p.GetNumber() == '1'][0].GetPosition()
new.SetPosition(pcbnew.VECTOR2I(p1.x + (new.GetPosition().x - cur1.x), p1.y + (new.GetPosition().y - cur1.y)))
new.SetReference(REF)
new.SetValue(old.GetValue())
new.SetPath(old.GetPath())
new.SetAttributes(pcbnew.FP_THROUGH_HOLE)
for f in old.GetFields():   # champs du schema (ex. Role) : sinon la verification PCB/schema signale un champ manquant
    if f.GetName() not in ('Reference', 'Value', 'Datasheet', 'Description'):
        new.SetField(f.GetName(), f.GetText())
        new.GetField(f.GetName()).SetVisible(False)
new.SetDNP(dnp)
new.SetLayer(layer)
for p in new.Pads():
    p.SetNet(nets[p.GetNumber()])
for t_new, t_old in ((new.Reference(), old.Reference()), (new.Value(), old.Value())):
    t_new.SetVisible(t_old.IsVisible())
b.Remove(old)
b.Add(new)
got = {p.GetNumber(): p.GetPosition() for p in new.Pads()}
print('pastilles', {k: (pcbnew.ToMM(v.x), pcbnew.ToMM(v.y)) for k, v in got.items()})
assert got['1'] == p1, (got['1'], p1)

if got['2'] != p2:
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(got['2'])
    t.SetEnd(p2)
    t.SetLayer(pcbnew.F_Cu)
    t.SetWidth(mm(0.4))
    t.SetNet(b.FindNet(pads['2'].GetNetname()))
    b.Add(t)

xs = [p1.x, p2.x, got['2'].x]
area = pcbnew.BOX2I(pcbnew.VECTOR2I(min(xs) - mm(2), p1.y - mm(2)), pcbnew.VECTOR2I(max(xs) - min(xs) + mm(4), mm(4)))
zones = [z for z in b.Zones() if z.GetBoundingBox().Intersects(area)]
print('zones recalculees :', [(z.GetNetname(), b.GetLayerName(z.GetFirstLayer())) for z in zones])
pcbnew.ZONE_FILLER(b).Fill(zones)
pcbnew.SaveBoard(dst, b)
print('ok ->', dst)
