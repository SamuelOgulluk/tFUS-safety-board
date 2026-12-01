exec(open('hardware/tools/route_tr_20261112.py', encoding='utf8').read())


def pv(ref, num, dx, dy):
    """via de plan (GND vers B.Cu, +3.3V vers In2) a cote d'une pastille, reliee par une piste courte."""
    p = pad(ref, num)
    pos = p.GetPosition()
    nt = p.GetNet()
    q = VECTOR2I(pos.x + mm(dx), pos.y + mm(dy))
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(pos); t.SetEnd(q); t.SetLayer(pcbnew.F_Cu); t.SetWidth(mm(0.25)); t.SetNet(nt); b.Add(t)
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(q); v.SetWidth(mm(0.6)); v.SetDrill(mm(0.3)); v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetNet(nt); b.Add(v)


pad('J15', '18').SetNet(b.FindNet('TR_IN'))
pv('U102', '3', 1.4, 1.4)
pv('U103', '3', -1.2, 1.2)
pv('U103', '5', 1.2, -1.2)
pv('C200', '2', 1.0, 0.0)
for net_, a, c in [('MRI_SIG', ('J24', '1'), ('R190', '1')),
                   ('MRI_GND', ('J24', '2'), ('D13', '2')),
                   ('MRI_GND', ('D13', '2'), ('U102', '2')),
                   ('TR_LED_A', ('R190', '2'), ('D13', '1')),
                   ('TR_LED_A', ('D13', '1'), ('U102', '1')),
                   ('TR_RAW', ('U102', '4'), ('R191', '2')),
                   ('TR_RAW', ('R191', '2'), ('U103', '2')),
                   ('TR_IN', ('U103', '4'), ('TP34', '1')),
                   ]:
    route(net_, a, c)
reach('TR_IN', (pcbnew.ToMM(pad('J15','18').GetPosition().x), pcbnew.ToMM(pad('J15','18').GetPosition().y)), 'depuis J15.18')
reach('TR_IN', (pcbnew.ToMM(pad('U103','4').GetPosition().x), pcbnew.ToMM(pad('U103','4').GetPosition().y)), 'depuis U103.4')
route('TR_IN', ('U103','4'), ('J15','18'))
route('+3.3V', ('R191', '1'), ('U103', '5'))
route('+3.3V', ('C200', '1'), ('U103', '5'))

# zone d'interdiction de cuivre (plans) sous le cote IRM
z = pcbnew.ZONE(b)
z.SetIsRuleArea(True)
ls = pcbnew.LSET()
ls.AddLayer(pcbnew.In2_Cu); ls.AddLayer(pcbnew.B_Cu)
z.SetLayerSet(ls)
z.SetDoNotAllowZoneFills(True); z.SetDoNotAllowTracks(False); z.SetDoNotAllowVias(False); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
z.SetZoneName('MRI_isolation_keepout')
o = z.Outline(); o.NewOutline()
for x, y in [(52.5, 113.0), (80.0, 113.0), (80.0, 132.4), (52.5, 132.4)]:
    o.Append(mm(x), mm(y))
b.Add(z)
filler = pcbnew.ZONE_FILLER(b)
filler.Fill(b.Zones())
