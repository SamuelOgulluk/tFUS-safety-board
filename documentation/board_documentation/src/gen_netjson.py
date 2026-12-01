"""Builds src/net.json (components and nets) from hardware/board_safety/board_safety.net, for gen_tables.py. Run from the project root."""
import json, sys

sys.path.insert(0, 'hardware/tools')
from kicad_edit import w, kids, get


def text(node):
    return str(node[1]).replace('{slash}', '/') if node and len(node) > 1 else ''


root = w.parse(open('hardware/board_safety/board_safety.net', encoding='utf8').read())
comps, nets = {}, {}
for c in kids(get(root, 'components'), 'comp'):
    comps[text(get(c, 'ref'))] = dict(value=text(get(c, 'value')), fp=text(get(c, 'footprint')), pins={})
for n in kids(get(root, 'nets'), 'net'):
    name = text(get(n, 'name'))
    for node in kids(n, 'node'):
        ref, pin, fn = text(get(node, 'ref')), text(get(node, 'pin')), text(get(node, 'pinfunction'))
        nets.setdefault(name, []).append([ref, pin, fn])
        comps[ref]['pins'][pin] = [name, fn]
json.dump(dict(comps=comps, nets=nets), open('documentation/board_documentation/src/net.json', 'w', encoding='utf8'))
print(len(comps), 'components,', len(nets), 'nets')
