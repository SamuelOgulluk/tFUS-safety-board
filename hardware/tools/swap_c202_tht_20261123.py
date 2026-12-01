"""C202 / C203 (condensateurs optionnels de 10 pF sur RF_CMP, J1, et RF2_CMP, J2) : empreinte CMS 0603 -> disque ceramique traversant.

Le composant est optionnel (DNP) et pense pour etre soude a la main apres mesure du bruit de RF_CMP sur le banc.
Empreinte : Capacitor_THT:C_Disc_D3.0mm_W2.0mm_P2.50mm (pas de 2,5 mm).
Le composant garde sa reference, sa valeur, son attribut DNP et son lien avec le symbole du schema.
La pastille 2 (GND) est decalee de <decalage_mm> vers la gauche par rapport a l'ancienne, la pastille 1 (RF_CMP) est a 2,5 mm a sa droite ;
deux pistes courtes les rattachent aux anciens departs de pistes (via GND, tronc RF_CMP).
Usage (racine du projet, KiCad ferme) :
  kicad python hardware/tools/swap_c202_tht_20261123.py <pcb_entree> <pcb_sortie> <decalage_mm> [reference]   (C202 : 0,15 ; C203 : voir ci-dessous)
"""
import sys
import pcbnew

src, dst, SHIFT = sys.argv[1], sys.argv[2], float(sys.argv[3])
REF = sys.argv[4] if len(sys.argv) > 4 else 'C202'
FP_LIB = 'C:/Program Files/KiCad/10.0/share/kicad/footprints/Capacitor_THT.pretty'
FP_NAME = 'C_Disc_D3.0mm_W2.0mm_P2.50mm'
mm = pcbnew.FromMM

b = pcbnew.LoadBoard(src)
old = b.FindFootprintByReference(REF)
assert old is not None and old.GetFPIDAsString() == 'Capacitor_SMD:C_0603_1608Metric', old.GetFPIDAsString()
pads = {p.GetNumber(): p for p in old.Pads()}
p1, p2 = pads['1'].GetPosition(), pads['2'].GetPosition()
nets = {n: p.GetNet() for n, p in pads.items()}
assert pads['2'].GetNetname() == 'GND'
NET1 = pads['1'].GetNetname()
layer = old.GetLayer()
dnp = old.IsDNP()

new = pcbnew.FootprintLoad(FP_LIB, FP_NAME)
assert new is not None
# pastille 1 d'abord, pastille 2 a +2,5 mm dans le repere local : avec 180 deg, a gauche en repere carte
new.SetOrientationDegrees(180)
# la pastille 2 (GND) se decale de SHIFT mm vers la gauche par rapport a l'ancienne ; la pastille 1 (RF_CMP) est a 2,5 mm a sa droite
new.SetPosition(pcbnew.VECTOR2I(p2.x + mm(2.5 - SHIFT), p2.y))
new.SetFPID(pcbnew.LIB_ID('Capacitor_THT', FP_NAME))   # FootprintLoad ne renseigne pas le nom de la bibliotheque
new.SetReference(REF)
new.SetValue(old.GetValue())
new.SetPath(old.GetPath())
new.SetAttributes(pcbnew.FP_THROUGH_HOLE)
new.SetDNP(dnp)
new.SetLayer(layer)
for p in new.Pads():
    p.SetNet(nets[p.GetNumber()])
# texte de reference / valeur : memes positions relatives que l'ancien
for t_new, t_old in ((new.Reference(), old.Reference()), (new.Value(), old.Value())):
    t_new.SetVisible(t_old.IsVisible())
b.Remove(old)
b.Add(new)

got = {p.GetNumber(): p.GetPosition() for p in new.Pads()}
print('pastilles', {k: (pcbnew.ToMM(v.x), pcbnew.ToMM(v.y)) for k, v in got.items()})

def track(a, c, netname, width_mm):
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(a)
    t.SetEnd(c)
    t.SetLayer(pcbnew.F_Cu)
    t.SetWidth(mm(width_mm))
    t.SetNet(b.FindNet(netname))
    b.Add(t)

if SHIFT > 0:
    # rattache les nouvelles pastilles aux anciens departs de pistes (GND -> via GND ; RF_CMP -> tronc RF_CMP)
    track(got['2'], p2, 'GND', 0.25)
    track(got['1'], p1, NET1, 0.4)
# les trous traversants decoupent les zones qui passent sous le composant : recalcul de ces zones seulement
area = pcbnew.BOX2I(pcbnew.VECTOR2I(min(p1.x, got['2'].x) - mm(2), p1.y - mm(2)), pcbnew.VECTOR2I(abs(p1.x - got['2'].x) + mm(4), mm(4)))
zones = [z for z in b.Zones() if z.GetBoundingBox().Intersects(area)]
print('zones recalculees :', [(z.GetNetname(), b.GetLayerName(z.GetFirstLayer())) for z in zones])
pcbnew.ZONE_FILLER(b).Fill(zones)
pcbnew.SaveBoard(dst, b)
print('ok ->', dst)
