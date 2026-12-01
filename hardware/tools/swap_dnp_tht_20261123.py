"""R195, R196, R197 (charges minimales DNP des alimentations isolees) : empreinte CMS 1206 -> resistance axiale traversante montee verticalement.

Empreinte : Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P2.54mm_Vertical (pas de 2,54 mm).
La pastille 1 ne bouge pas ; la pastille 2 passe a 2,54 mm de la pastille 1, dans la direction la plus proche de l'ancienne ;
une piste courte la rattache a l'ancien depart de piste. Le composant garde reference, valeur, attribut DNP, champs et lien avec le schema.
Usage (racine du projet, KiCad ferme) : kicad python hardware/tools/swap_dnp_tht_20261123.py <pcb_entree> <pcb_sortie> [REF=pastille_fixe[,angle] ...]
"""
import math
import os
import sys
import pcbnew

src, dst = sys.argv[1], sys.argv[2]
PLAN = {}
for a in sys.argv[3:]:
    r, v = a.split('=')
    fx, _, an = v.partition(',')
    PLAN[r] = (fx, int(an) if an else None)
TFP = os.environ.get('TFP', 'R_Axial_DIN0207_L6.3mm_D2.5mm_P2.54mm_Vertical')   # empreinte traversante (variable d'environnement pour essayer d'autres boitiers)
SWAPS = [(r, 'Resistor_SMD:R_1206_3216Metric', 'Resistor_THT', TFP) for r in ('R195', 'R196', 'R197')]
mm = pcbnew.FromMM
tomm = pcbnew.ToMM
b = pcbnew.LoadBoard(src)
touched = []


def track_width_at(pos, netname):
    best = None
    for t in b.GetTracks():
        if type(t).__name__ == 'PCB_VIA' or t.GetNetname() != netname:
            continue
        for q in (t.GetStart(), t.GetEnd()):
            if math.hypot(tomm(q.x - pos.x), tomm(q.y - pos.y)) < 0.05:
                best = t.GetWidth()
    return best or mm(0.4)


for ref, old_fpid, lib, name in SWAPS:
    if PLAN and ref not in PLAN:
        continue
    FIX, FORCED = PLAN.get(ref, ('1', None))
    OTH = '2' if FIX == '1' else '1'
    old = b.FindFootprintByReference(ref)
    assert old is not None and old.GetFPIDAsString() == old_fpid, (ref, old.GetFPIDAsString())
    pads = {p.GetNumber(): p for p in old.Pads()}
    p1, p2 = pads[FIX].GetPosition(), pads[OTH].GetPosition()   # p1 = pastille qui ne bouge pas, p2 = l'autre
    nets = {n: p.GetNet() for n, p in pads.items()}
    netname = {n: p.GetNetname() for n, p in pads.items()}
    dnp, layer = old.IsDNP(), old.GetLayer()
    vec = (tomm(p2.x - p1.x), tomm(p2.y - p1.y))

    new = pcbnew.FootprintLoad('C:/Program Files/KiCad/10.0/share/kicad/footprints/%s.pretty' % lib, name)
    assert new is not None, name
    new.SetFPID(pcbnew.LIB_ID(lib, name))
    # direction : on choisit l'orientation dont le vecteur pastille1 -> pastille2 est le plus proche de l'ancien
    best, best_dot = 0, -9
    for ang in ((FORCED,) if FORCED is not None else (0, 90, 180, 270)):
        new.SetOrientationDegrees(ang)
        q = {p.GetNumber(): p.GetPosition() for p in new.Pads()}
        v = (tomm(q[OTH].x - q[FIX].x), tomm(q[OTH].y - q[FIX].y))
        dot = (v[0] * vec[0] + v[1] * vec[1]) / (math.hypot(*v) * math.hypot(*vec))
        if dot > best_dot:
            best, best_dot = ang, dot
    new.SetOrientationDegrees(best)
    cur1 = [p for p in new.Pads() if p.GetNumber() == FIX][0].GetPosition()
    new.SetPosition(pcbnew.VECTOR2I(p1.x + (new.GetPosition().x - cur1.x), p1.y + (new.GetPosition().y - cur1.y)))
    new.SetReference(ref)
    new.SetValue(old.GetValue())
    new.SetPath(old.GetPath())
    new.SetAttributes(pcbnew.FP_THROUGH_HOLE)
    for f in old.GetFields():
        if f.GetName() not in ('Reference', 'Value', 'Datasheet', 'Description'):
            new.SetField(f.GetName(), f.GetText())
            new.GetField(f.GetName()).SetVisible(False)
    new.SetDNP(dnp)
    new.SetLayer(layer)
    for p in new.Pads():
        p.SetNet(nets[p.GetNumber()])
    for t_new, t_old in ((new.Reference(), old.Reference()), (new.Value(), old.Value())):
        t_new.SetVisible(t_old.IsVisible())
    w1 = track_width_at(p1, netname[FIX])
    w2 = track_width_at(p2, netname[OTH])
    b.Remove(old)
    b.Add(new)
    got = {p.GetNumber(): p.GetPosition() for p in new.Pads()}
    print(ref, 'orientation', best, 'pastilles', {k: (tomm(v.x), tomm(v.y)) for k, v in got.items()}, 'ancienne p2', (tomm(p2.x), tomm(p2.y)))
    assert got[FIX] == p1
    if got[OTH] != p2:
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(got[OTH])
        t.SetEnd(p2)
        t.SetLayer(layer if layer in (pcbnew.F_Cu, pcbnew.B_Cu) else pcbnew.F_Cu)
        t.SetWidth(w2)
        t.SetNet(b.FindNet(netname[OTH]))
        b.Add(t)
    touched.append((p1, p2, got[OTH]))

zones = {}
for p1, p2, g2 in touched:
    xs, ys = [p1.x, p2.x, g2.x], [p1.y, p2.y, g2.y]
    area = pcbnew.BOX2I(pcbnew.VECTOR2I(min(xs) - mm(2), min(ys) - mm(2)), pcbnew.VECTOR2I(max(xs) - min(xs) + mm(4), max(ys) - min(ys) + mm(4)))
    for z in b.Zones():
        if z.GetBoundingBox().Intersects(area):
            zones[z.m_Uuid.AsString()] = z
zones = list(zones.values())
print('zones recalculees :', sorted({(z.GetNetname(), b.GetLayerName(z.GetFirstLayer())) for z in zones}))
pcbnew.ZONE_FILLER(b).Fill(zones)
pcbnew.SaveBoard(dst, b)
print('ok ->', dst)
