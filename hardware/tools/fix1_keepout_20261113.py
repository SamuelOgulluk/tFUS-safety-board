import pcbnew, sys
from pcbnew import VECTOR2I, FromMM as mm
D = sys.argv[1]
b = pcbnew.LoadBoard(D + '/board_safety.kicad_pcb')
z = pcbnew.ZONE(b)
z.SetIsRuleArea(True)
ls = pcbnew.LSET(); ls.AddLayer(pcbnew.In2_Cu); ls.AddLayer(pcbnew.B_Cu)
z.SetLayerSet(ls)
z.SetDoNotAllowZoneFills(True); z.SetDoNotAllowTracks(False); z.SetDoNotAllowVias(False); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
z.SetZoneName('MRI_isolation_keepout_J24')
o = z.Outline(); o.NewOutline()
for x, y in [(25.5, 119.0), (52.5, 119.0), (52.5, 129.0), (25.5, 129.0)]:
    o.Append(mm(x), mm(y))
b.Add(z)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(D + '/board_safety.kicad_pcb')
print('ok')
