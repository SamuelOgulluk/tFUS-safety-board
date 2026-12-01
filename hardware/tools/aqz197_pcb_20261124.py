"""PCB : U4 Finder 34.81 -> AQZ197 (Safety:AQZ197_SIL4) + R216 (330 ohm, 0603). AUCUNE piste n'est creee, deplacee ou supprimee.
Pastilles de U4 (memes numeros A2, A1, 14, 11) : A2 reste a (185.37, 95.50) ; les autres suivent le pas du boitier.
Usage (racine du projet, KiCad FERME) : kicad python hardware/tools/aqz197_pcb_20261124.py <pcb_entree> <pcb_sortie>
"""
import sys
import pcbnew

src, dst = sys.argv[1:3]
mm, tomm = pcbnew.FromMM, pcbnew.ToMM
V = pcbnew.VECTOR2I
b = pcbnew.LoadBoard(src)
LIB = 'hardware/board_safety/Safety.pretty'
RLIB = 'C:/Program Files/KiCad/10.0/share/kicad/footprints/Resistor_SMD.pretty'

old = b.FindFootprintByReference('U4')
nets = {p.GetNumber(): p.GetNetname() for p in old.Pads()}
print('anciennes pastilles U4 :', {p.GetNumber(): (round(tomm(p.GetPosition().x), 2), round(tomm(p.GetPosition().y), 2)) for p in old.Pads()})
val = 'AQZ197'
new = pcbnew.FootprintLoad(LIB, 'AQZ197_SIL4')
new.SetFPID(pcbnew.LIB_ID('Safety', 'AQZ197_SIL4'))
new.SetReference('U4')
new.SetValue(val)
new.SetOrientationDegrees(0)
new.SetPosition(V(mm(185.37), mm(95.5)))
# nets : A2 passe sur le nouveau net de R216
nl = b.GetNetInfo().NetsByName()
n2 = pcbnew.NETINFO_ITEM(b, 'Net-(R216-Pad2)')
b.Add(n2)
want = {'A2': 'Net-(R216-Pad2)', 'A1': nets['A1'], '14': nets['14'], '11': nets['11']}
for p in new.Pads():
    p.SetNet(b.FindNet(want[p.GetNumber()]))
r = pcbnew.FootprintLoad(RLIB, 'R_0603_1608Metric')
r.SetFPID(pcbnew.LIB_ID('Resistor_SMD', 'R_0603_1608Metric'))
r.SetReference('R216')
r.SetValue('330')
r.SetPosition(V(mm(182.0), mm(95.0)))
r.SetOrientationDegrees(90)
pads = {p.GetNumber(): p for p in r.Pads()}
pads['1'].SetNet(b.FindNet('SSR_RETURN'))
pads['2'].SetNet(b.FindNet('Net-(R216-Pad2)'))
# champs supplementaires de l'ancien U4 (RS Part Number, etc.) recopies
try:
    have = {f.GetName() for f in new.GetFields()}
    for f in old.GetFields():
        if f.GetName() not in have and f.GetName() not in ('Reference', 'Value', 'Footprint', 'Datasheet', 'Description'):
            nf = pcbnew.PCB_FIELD(new, new.GetFieldCount(), f.GetName())
            nf.SetText(f.GetText())
            nf.SetVisible(False)
            new.AddField(nf)
except Exception as e:
    print('champs non recopies :', e)
b.Remove(old)
b.Add(new)
b.Add(r)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(dst, b)
print('nouvelles pastilles U4 :', {p.GetNumber(): (round(tomm(p.GetPosition().x), 2), round(tomm(p.GetPosition().y), 2)) for p in new.Pads()})
print('ok ->', dst)
