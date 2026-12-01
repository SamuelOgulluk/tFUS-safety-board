"""Relie dans le PCB les broches MON des supports Nucleo (J14, J15) a leurs reseaux du schema (PWR5_OK_MON, CLEAR_N_MON, V_DET_HI_MON, ...).

Dans le PCB ces pastilles portaient encore un reseau 'unconnected-(...)' : aucun chevelu ne les reliait aux nouvelles resistances.
Seules les pastilles sans piste ET dont le reseau PCB est de type 'unconnected-' sont modifiees ; rien n'est route.
Usage (racine du projet, KiCad FERME) : kicad python hardware/tools/fix_mon_nets_20261123.py <pcb_entree> <pcb_sortie> <netlist .net exportee du schema>
"""
import re
import sys
import pcbnew

src, dst, netf = sys.argv[1:4]
net = open(netf, encoding='utf8').read()
part = net[net.index('\t(nets'):]
want = {}
for blk in re.split(r'\n\t\t\(net\n', part)[1:]:
    name = re.search(r'\(name "([^"]*)"\)', blk).group(1)
    for r, p in re.findall(r'\(ref "([^"]+)"\)\s*\(pin "([^"]+)"\)', blk):
        if r in ('J14', 'J15'):
            want[(r, p)] = name
b = pcbnew.LoadBoard(src)
tracked = set()
for t in b.GetTracks():
    tracked.add(t.GetNetname())
changed = []
for ref in ('J14', 'J15'):
    f = b.FindFootprintByReference(ref)
    for p in f.Pads():
        key = (ref, p.GetNumber())
        cur = p.GetNetname()
        tgt = want.get(key)
        if tgt and cur != tgt and cur.startswith('unconnected-') and not tgt.startswith('unconnected-') and cur not in tracked:
            ni = b.FindNet(tgt)
            if ni is None:
                ni = pcbnew.NETINFO_ITEM(b, tgt)
                b.Add(ni)
            p.SetNet(ni)
            changed.append((ref, p.GetNumber(), cur, tgt))
for c in changed:
    print(c)
pcbnew.SaveBoard(dst, b)
print(len(changed), 'pastilles reliees ->', dst)
