"""Nettoyage du PCB sans toucher au routage (aucune piste, aucun via, aucune pastille deplaces ou supprimes).

 1. supprime les petites zones de la couche 3 (In2.Cu) designees par le DRC comme ilots de cuivre isoles (sans via ni broche traversante : elles ne servent a rien) ;
 2. petite zone +5V de U100.1 (frein thermique incomplet) : connexion pleine des pastilles au lieu de ponts thermiques ;
 3. serigraphie : les references (C118, C182, C194, J23, R117, R166, C32, R18, R5, U58, R175, TP3, R77, TP13...) qui se chevauchent ou passent sur une pastille sont deplacees
    a la premiere place libre autour de leur composant ; masquees seulement si rien n'est libre.
Usage (racine du projet, KiCad FERME) : kicad python hardware/tools/nettoyage_drc_20261123.py <pcb_entree> <pcb_sortie> <drc.json de l'entree>
"""
import json
import re
import sys
import pcbnew

src, dst, drcf = sys.argv[1:4]
mm, tomm = pcbnew.FromMM, pcbnew.ToMM
V = pcbnew.VECTOR2I
b = pcbnew.LoadBoard(src)
drc = json.load(open(drcf, encoding='utf8'))
IN2 = b.GetLayerID('In2.Cu')

# ---- 1. ilots isoles
pts = [(i['pos']['x'], i['pos']['y']) for v in drc['violations'] if v['type'] == 'isolated_copper' for i in v['items']]
gone = set()
for (x, y) in pts:
    for z in b.Zones():
        if z.GetIsRuleArea() or z.GetLayer() != IN2:
            continue
        bb = z.GetBoundingBox()
        if bb.GetWidth() > mm(15) or bb.GetHeight() > mm(15):
            continue
        if tomm(bb.GetX()) - 0.3 <= x <= tomm(bb.GetRight()) + 0.3 and tomm(bb.GetY()) - 0.3 <= y <= tomm(bb.GetBottom()) + 0.3:
            gone.add(z.m_Uuid.AsString())
# ---- 2. frein thermique
for v in drc['violations']:
    if v['type'] != 'starved_thermal':
        continue
    x, y = v['items'][0]['pos']['x'], v['items'][0]['pos']['y']
    for z in b.Zones():
        if z.GetIsRuleArea() or z.GetLayer() != IN2:
            continue
        bb = z.GetBoundingBox()
        if bb.GetWidth() > mm(15) or bb.GetHeight() > mm(15) or z.GetNetname() != '+5V':
            continue
        if tomm(bb.GetX()) - 0.3 <= x <= tomm(bb.GetRight()) + 0.3 and tomm(bb.GetY()) - 0.3 <= y <= tomm(bb.GetBottom()) + 0.3:
            z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
            print('zone', z.GetNetname(), 'en (%.1f ; %.1f) : connexion pleine' % (x, y))

# ---- 3. serigraphie
refs = set()
for v in drc['violations']:
    if v['type'] in ('silk_overlap', 'silk_over_copper'):
        for i in v['items']:
            m = re.search(r'[Cc]hamp r[ée]f[ée]rence de (\S+)', i['description'])
            if m:
                refs.add(m.group(1))
print('references a replacer :', sorted(refs))

def box(item):
    q = item.GetBoundingBox()
    return (tomm(q.GetX()), tomm(q.GetY()), tomm(q.GetRight()), tomm(q.GetBottom()))

def hits(a, c, m=0.2):
    return a[2] > c[0] - m and a[0] < c[2] + m and a[3] > c[1] - m and a[1] < c[3] + m

def obstacles(skip_field=None):
    out = []
    for f in b.GetFootprints():
        for p in f.Pads():
            out.append(box(p))
        for g in f.GraphicalItems():
            if g.GetLayer() in (pcbnew.F_SilkS,):
                out.append(box(g))
        for fld in (f.Reference(), f.Value()):
            if fld is not skip_field and fld.IsVisible() and fld.GetLayer() == pcbnew.F_SilkS:
                out.append(box(fld))
    for d in b.GetDrawings():
        if d.GetLayer() == pcbnew.F_SilkS:
            out.append(box(d))
    return out

moved, hidden = [], []
for r in sorted(refs):
    f = b.FindFootprintByReference(r)
    if f is None:
        continue
    ref = f.Reference()
    tb = box(ref)
    w, h = tb[2] - tb[0], tb[3] - tb[1]
    fb = f.GetBoundingBox(False)
    fx0, fy0, fx1, fy1 = tomm(fb.GetX()), tomm(fb.GetY()), tomm(fb.GetRight()), tomm(fb.GetBottom())
    cx, cy = (fx0 + fx1) / 2, (fy0 + fy1) / 2
    obs = obstacles(skip_field=ref)
    cands = []
    for d in (0.4, 1.0, 1.8, 3.0, 4.5):
        cands += [(cx, fy0 - h / 2 - d), (cx, fy1 + h / 2 + d), (fx0 - w / 2 - d, cy), (fx1 + w / 2 + d, cy),
                  (fx0 + w / 2, fy0 - h / 2 - d), (fx1 - w / 2, fy0 - h / 2 - d), (fx0 + w / 2, fy1 + h / 2 + d), (fx1 - w / 2, fy1 + h / 2 + d)]
    placed = None
    size0 = ref.GetTextSize()
    th0 = ref.GetTextThickness()
    for fac in (1.0, 0.8):
        w2, h2 = w * fac, h * fac
        for (px, py) in cands:
            nb = (px - w2 / 2, py - h2 / 2, px + w2 / 2, py + h2 / 2)
            if nb[0] < 22 or nb[2] > 268 or nb[1] < 25 or nb[3] > 139:
                continue
            if not any(hits(nb, o, 0.12) for o in obs):
                placed = (px, py, fac)
                break
        if placed:
            break
    if placed:
        if placed[2] < 1.0:
            ref.SetTextSize(V(int(size0.x * placed[2]), int(size0.y * placed[2])))
            ref.SetTextThickness(int(th0 * placed[2]))
        ref.SetPosition(V(mm(placed[0]), mm(placed[1])))
        moved.append((r, round(placed[0], 1), round(placed[1], 1), placed[2]))
    else:
        hidden.append(r)
print('references deplacees :', moved)
print('references laissees en place (aucune place libre) :', hidden)

zs = []
for z in b.Zones():
    if not z.GetIsRuleArea() and z.m_Uuid.AsString() not in gone:
        zs.append(z)
removed = []
for z in list(b.Zones()):
    if z.m_Uuid.AsString() in gone:
        bb = z.GetBoundingBox()
        removed.append((z.GetNetname(), round(tomm(bb.GetX()), 1), round(tomm(bb.GetY()), 1)))
        b.Remove(z)
print(len(removed), 'ilots supprimes :', removed)

print(len(zs), 'zones a remplir')
pcbnew.ZONE_FILLER(b).Fill(zs)
pcbnew.SaveBoard(dst, b)
print('ok ->', dst)
