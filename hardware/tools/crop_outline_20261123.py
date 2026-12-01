"""Recadre le contour de carte (Edge.Cuts) sur la carte compactee : bord du bas 150,0 -> 139,0 mm.

Le contenu (pistes et pastilles) s'arrete a y = 137,35 mm. J25 (SMA de bord, face vers le bas) est decale de la meme quantite
pour que sa face reste a 2,54 mm de la pastille centrale du bord (comme J1/J2) ; ses liaisons sont prolongees par des pistes droites.
Les bords gauche (21,0), haut (24,26) et droit (269,0) ne changent pas : les connecteurs de bord y sont alignes.
Usage (racine du projet, KiCad ferme) : kicad python hardware/tools/crop_outline_20261123.py <pcb_entree> <pcb_sortie>
"""
import math
import sys
import pcbnew

src, dst = sys.argv[1], sys.argv[2]
OLD_Y, NEW_Y = 150.0, 139.0
mm, tomm = pcbnew.FromMM, pcbnew.ToMM
b = pcbnew.LoadBoard(src)

n = 0
for d in b.GetDrawings():
    if d.GetLayer() != pcbnew.Edge_Cuts:
        continue
    for get, setter in ((d.GetStart, d.SetStart), (d.GetEnd, d.SetEnd)):
        p = get()
        if abs(tomm(p.y) - OLD_Y) < 0.01:
            setter(pcbnew.VECTOR2I(p.x, mm(NEW_Y)))
            n += 1
assert n == 4, n

j25 = b.FindFootprintByReference('J25')
dy = mm(NEW_Y - OLD_Y) + 0  # decalage de l'edge
shift = mm(NEW_Y - 134.04 + 2.54 - 2.54) if False else None
# position cible : face a 2,54 mm de la pastille centrale -> y = NEW_Y - 2.54
old_pos = j25.GetPosition()
target_y = mm(NEW_Y - 2.54)
old_pads = {id(p): (p, p.GetPosition()) for p in j25.Pads()}
old_xy = {p.GetNumber() + str(i): (p.GetPosition(), p.GetNetname()) for i, p in enumerate(j25.Pads())}
j25.SetPosition(pcbnew.VECTOR2I(old_pos.x, target_y))
dyj = target_y - old_pos.y
print('J25 : y', tomm(old_pos.y), '->', tomm(target_y))
for i, p in enumerate(j25.Pads()):
    pos0, net = old_xy[p.GetNumber() + str(i)]
    newpos = p.GetPosition()
    for t in list(b.GetTracks()):
        if type(t).__name__ == 'PCB_VIA' or t.GetNetname() != net:
            continue
        for q in (t.GetStart(), t.GetEnd()):
            if math.hypot(tomm(q.x - pos0.x), tomm(q.y - pos0.y)) < 0.05:
                s = pcbnew.PCB_TRACK(b)
                s.SetStart(pos0)
                s.SetEnd(newpos)
                s.SetLayer(t.GetLayer())
                s.SetWidth(t.GetWidth())
                s.SetNet(t.GetNet())
                b.Add(s)
                print('  liaison', p.GetNumber(), net, (round(tomm(pos0.x), 2), round(tomm(pos0.y), 2)), '->', (round(tomm(newpos.x), 2), round(tomm(newpos.y), 2)), b.GetLayerName(t.GetLayer()))
                break
        else:
            continue
        break

# contenu restant sous le nouveau bord ?
low = []
for f in b.GetFootprints():
    for p in f.Pads():
        if tomm(p.GetBoundingBox().GetBottom()) > NEW_Y - 0.2 and f.GetReference() != 'J25':
            low.append((f.GetReference(), p.GetNumber()))
print('pastilles trop pres du nouveau bord :', low)
area = pcbnew.BOX2I(pcbnew.VECTOR2I(mm(20), mm(NEW_Y - 20)), pcbnew.VECTOR2I(mm(252), mm(40)))
zones = [z for z in b.Zones() if z.GetBoundingBox().Intersects(area)]
print('zones recalculees :', sorted({(z.GetNetname(), b.GetLayerName(z.GetFirstLayer())) for z in zones}))
pcbnew.ZONE_FILLER(b).Fill(zones)
pcbnew.SaveBoard(dst, b)
print('ok ->', dst)
