"""Dumps the In2.Cu copper (plane fills per net, tracks, vias, through-hole pads) and the board outline to src/in2.json. Run with the KiCad Python: 'C:/Program Files/KiCad/10.0/bin/python.exe'."""
import json, pcbnew
b = pcbnew.LoadBoard('hardware/board_safety/board_safety.kicad_pcb')
mm = pcbnew.ToMM
L = b.GetLayerID('In2.Cu')
out = dict(zones=[], tracks=[], vias=[], pads=[])
for z in b.Zones():
    if z.GetIsRuleArea() or not z.IsOnLayer(L):
        continue
    ps = z.GetFilledPolysList(L)
    polys = []
    for i in range(ps.OutlineCount()):
        o = ps.Outline(i)
        rings = [[(mm(o.CPoint(k).x), mm(o.CPoint(k).y)) for k in range(o.PointCount())]]
        for h in range(ps.HoleCount(i)):
            hh = ps.Hole(i, h)
            rings.append([(mm(hh.CPoint(k).x), mm(hh.CPoint(k).y)) for k in range(hh.PointCount())])
        polys.append(rings)
    out['zones'].append(dict(net=z.GetNetname(), polys=polys))
for t in b.GetTracks():
    if t.GetClass() == 'PCB_VIA':
        out['vias'].append((mm(t.GetPosition().x), mm(t.GetPosition().y), mm(t.GetWidth(L)), t.GetNetname()))
    elif t.IsOnLayer(L):
        out['tracks'].append((mm(t.GetStart().x), mm(t.GetStart().y), mm(t.GetEnd().x), mm(t.GetEnd().y), mm(t.GetWidth()), t.GetNetname()))
for f in b.GetFootprints():
    for p in f.Pads():
        if p.HasHole():
            out['pads'].append((mm(p.GetPosition().x), mm(p.GetPosition().y), mm(min(p.GetSizeX(), p.GetSizeY())), p.GetNetname()))
e = b.GetBoardEdgesBoundingBox()
out['bbox'] = [mm(e.GetLeft()), mm(e.GetTop()), mm(e.GetRight()), mm(e.GetBottom())]
out['edge'] = []
for d in b.GetDrawings():
    if d.GetLayer() == pcbnew.Edge_Cuts:
        bb = d.GetBoundingBox()
        out['edge'].append([mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())])
json.dump(out, open('documentation/board_documentation/src/in2.json', 'w'))
print({k: len(v) for k, v in out.items() if isinstance(v, list)}, set(z['net'] for z in out['zones']))
