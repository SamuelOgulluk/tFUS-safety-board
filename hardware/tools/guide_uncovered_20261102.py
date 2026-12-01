import sys, re, glob, collections, os
import xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(__file__))
from guide_carte_content_standard_20261030 import GROUPS

cov = {t.partition('@')[0] for g in GROUPS for t in g['refs']}
t = ET.parse(os.path.join(os.path.dirname(__file__), '../output/nucleo_restore_20261102/net_final.xml')).getroot()
comps = {c.get('ref'): c.findtext('value') for c in t.iter('comp')}
sheetof = {}
for f in glob.glob(os.path.join(os.path.dirname(__file__), '../board_safety/*.kicad_sch')):
    s = open(f, encoding='utf8').read()
    for m in re.finditer(r'\(reference "([^"]+)"\)', s):
        sheetof.setdefault(m.group(1), set()).add(os.path.basename(f))
key = lambda x: (re.sub(r'\d', '', x), int(re.sub(r'\D', '', x) or 0))
unc = [r for r in comps if r not in cov]
print(len(comps), 'components,', len(unc), 'hors groupes existants')
by = collections.defaultdict(list)
for r in unc:
    by[tuple(sorted(sheetof.get(r, ['?'])))].append(r)
for k, v in by.items():
    print(k, len(v), ' '.join(f'{r}={comps[r]}' for r in sorted(v, key=key)))
stale = sorted(cov - set(comps), key=key)
print('references de groupes absentes du schema :', stale)
