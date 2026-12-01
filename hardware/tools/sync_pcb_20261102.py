"""Synchronise board_safety.kicad_pcb avec les schemas (equivalent de « Mettre a jour le PCB depuis le schema »).

Edition texte du fichier KiCad 10 (les liaisons Python pcbnew SWIG de KiCad 10.0.6 perdent le type des objets).
Usage : python hardware/tools/sync_pcb_20261102.py <netlist kicadsexpr> <pcb>
- empreinte deja presente et identique : position, rotation et dessin conserves ; valeur, lien et nets mis a jour ;
- empreinte differente : remplacee par celle de la bibliotheque a la meme position (rotations existantes toutes a 0) ;
- composant absent du PCB : ajoute en ligne sous les composants existants ;
- empreinte absente du schema : retiree.
Le PCB n'a aucune piste ; les zones gardent leur net par nom.
"""
import sys, re, json, uuid
from pathlib import Path

NET, PCB = Path(sys.argv[1]), Path(sys.argv[2])
LIB = Path('C:/Program Files/KiCad/10.0/share/kicad/footprints')


def sexp(s):
    toks = re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+', s); st = [[]]
    for t in toks:
        if t == '(': st.append([])
        elif t == ')': x = st.pop(); st[-1].append(x)
        else: st[-1].append(json.loads(t) if t.startswith('"') else t)
    return st[0][0]


def kid(n, k): return next((x for x in n if isinstance(x, list) and x and x[0] == k), None)
def q(v): return json.dumps(v, ensure_ascii=False)


root = sexp(NET.read_text(encoding='utf8'))
comps = {}
for c in kid(root, 'components')[1:]:
    sp = kid(c, 'sheetpath')
    props = {kid(p, 'name')[1]: (kid(p, 'value') or [0, ''])[1] for p in c if isinstance(p, list) and p[0] == 'property' and kid(p, 'name')}
    comps[kid(c, 'ref')[1]] = dict(value=kid(c, 'value')[1], fp=(kid(c, 'footprint') or [0, ''])[1],
                                   path=kid(sp, 'tstamps')[1] + kid(c, 'tstamps')[1], sheet=kid(sp, 'names')[1],
                                   sheetfile=props.get('Sheetfile', ''),
                                   fields={kid(f, 'name')[1]: (f[2] if len(f) > 2 else '') for f in (kid(c, 'fields') or [])[1:]
                                           if kid(f, 'name')[1] != 'Footprint'},
                                   attrs=[a for a in ('exclude_from_bom', 'dnp') if a in props])
pinnet = {}
for n in kid(root, 'nets')[1:]:
    for node in [x for x in n if isinstance(x, list) and x[0] == 'node']:
        pinnet[(kid(node, 'ref')[1], kid(node, 'pin')[1])] = kid(n, 'name')[1]

s = PCB.read_text(encoding='utf8')
blocks = list(re.finditer(r'\n\t\(footprint "([^"]+)"[\s\S]*?\n\t\)(?=\n)', s))


def setprop(b, key, val):
    return re.sub(r'(\(property "%s" )"[^"]*"' % key, lambda m: m.group(1) + q(val), b, count=1)


def setline(b, key, val, after):
    if re.search(r'\n\t\t\(%s "' % key, b):
        return re.sub(r'(\n\t\t\(%s )"[^"]*"' % key, lambda m: m.group(1) + q(val), b, count=1)
    i = b.index(after) + len(after)
    return b[:i] + f'\n\t\t({key} {q(val)})' + b[i:]


def nets(b, ref):
    def pad(m):
        p = m.group(0); num = re.match(r'\n\t\t\(pad "([^"]*)"', p).group(1)
        p = re.sub(r'\n\t\t\t\(net (?:\d+ )?"[^"]*"\)', '', p)
        n = pinnet.get((ref, num))
        if n:
            p = p[:-len('\n\t\t)')] + f'\n\t\t\t(net {q(n)})\n\t\t)'
        return p
    return re.sub(r'\n\t\t\(pad "[\s\S]*?\n\t\t\)', pad, b)


def fresh(libid, at):
    lib, name = libid.split(':', 1)
    t = (LIB / f'{lib}.pretty' / f'{name}.kicad_mod').read_text(encoding='utf8')
    t = re.sub(r'\n\t\((version|generator|generator_version) [^\n]*', '', t)
    t = t.replace(f'(footprint {q(name)}', f'(footprint {q(libid)}', 1)
    t = re.sub(r'(\n\t\(layer "[^"]+"\))', lambda m: m.group(1) + f'\n\t(uuid "{uuid.uuid4()}")\n\t(at {at})', t, count=1)
    t = '\n'.join('\t' + l if l else l for l in t.strip('\n').split('\n'))   # indentation de niveau carte
    return '\n' + t


def finish(b, ref, c):
    b = setprop(setprop(b, 'Reference', ref), 'Value', c['value'])
    props = list(re.finditer(r'\n\t\t\(property "[^"]+"[\s\S]*?\n\t\t\)', b))
    b = setline(b, 'path', c['path'], props[-1].group(0))
    b = setline(b, 'sheetname', c['sheet'], re.search(r'\n\t\t\(path "[^"]*"\)', b).group(0))
    b = setline(b, 'sheetfile', c['sheetfile'], re.search(r'\n\t\t\(sheetname "[^"]*"\)', b).group(0))
    for key, val in c['fields'].items():
        if re.search(r'\(property %s ' % re.escape(q(key)), b):
            b = setprop(b, re.escape(key), val)
        else:
            end = list(re.finditer(r'\n\t\t\(property "[^"]+"[\s\S]*?\n\t\t\)', b))[-1].end()
            b = b[:end] + (f'\n\t\t(property {q(key)} {q(val)}\n\t\t\t(at 0 0 0)\n\t\t\t(layer "F.Fab")\n\t\t\t(hide yes)'
                           f'\n\t\t\t(uuid "{uuid.uuid4()}")\n\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t)\n\t\t\t)\n\t\t)') + b[end:]
    m = re.search(r'\n\t\t\(attr([^)]*)\)', b)
    want = [a for a in ('exclude_from_bom', 'dnp') if a in c['attrs']]
    if m:
        toks = [t for t in m.group(1).split() if t not in ('exclude_from_bom', 'dnp')] + want
        b = b[:m.start()] + '\n\t\t(attr ' + ' '.join(toks) + ')' + b[m.end():]
    elif want:
        i = re.search(r'\n\t\t\(sheetfile "[^"]*"\)', b).end()
        b = b[:i] + '\n\t\t(attr ' + ' '.join(want) + ')' + b[i:]
    return nets(b, ref)


log = dict(kept=0, replaced=[], removed=[], added=[])
out, last, seen, maxy, minx = [], 0, set(), 0.0, 1e9
for m in blocks:
    b = m.group(0); libid = m.group(1)
    ref = re.search(r'\(property "Reference" "([^"]*)"', b).group(1)
    at = re.search(r'\n\t\t\(at ([^)]*)\)', b).group(1)
    x, y = map(float, at.split()[:2]); maxy = max(maxy, y); minx = min(minx, x)
    out.append(s[last:m.start()]); last = m.end()
    if ref not in comps and (ref.startswith('H') or 'board_only' in b):   # trous de fixation : pas de symbole
        out.append(b); continue
    if ref not in comps:
        log['removed'].append(ref); continue
    seen.add(ref); c = comps[ref]
    if libid != c['fp']:
        assert len(at.split()) == 2 or float(at.split()[2]) == 0, (ref, at)
        b = fresh(c['fp'], at); log['replaced'].append(ref)
    else:
        log['kept'] += 1
    out.append(finish(b, ref, c))
tail = s[last:]
slot = 0
for ref in sorted(set(comps) - seen, key=lambda r: (re.sub(r'\d', '', r), int(re.sub(r'\D', '', r) or 0))):
    c = comps[ref]
    if not c['fp']:
        continue
    at = f'{minx + 20 * (slot % 12):.3f} {maxy + 25 + 15 * (slot // 12):.3f}'; slot += 1
    out.append(finish(fresh(c['fp'], at), ref, c)); log['added'].append(ref)
s = ''.join(out) + tail
PCB.write_text(s, encoding='utf8')
print(json.dumps({k: (v if isinstance(v, int) else [len(v), ' '.join(v)]) for k, v in log.items()}, ensure_ascii=False))
