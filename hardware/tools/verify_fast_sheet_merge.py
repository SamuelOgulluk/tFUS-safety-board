"""Prove the sheet merge preserves physical components, identities and pin nets."""
from pathlib import Path
import xml.etree.ElementTree as E
import json
import kicad_edit as k

b=E.parse('tmp/before_merge_fast.xml');a=E.parse('tmp/after_merge_fast.xml')
def components(r):return {c.get('ref'):(c.findtext('value'),c.findtext('footprint')) for c in r.findall('./components/comp')}
def nets(r):return {frozenset((p.get('ref'),p.get('pin')) for p in n.findall('node')) for n in r.findall('./nets/net')}
assert components(a)==components(b),'Physical component, value or footprint changed'
assert nets(a)==nets(b),'Pin connectivity changed'
snap=Path('tmp/before_merge_fast_20261023')
sources=['detection_rapide.kicad_sch','seuils_stm32.kicad_sch','protection_j2.kicad_sch']
def identities(root):
    return {str(k.prop(s,'Reference')[2]):str(k.get(s,'uuid')[1]) for s in k.kids(root,'symbol') if not str(k.prop(s,'Reference')[2]).startswith('#')}
expected={}
for f in sources:expected.update(identities(k.parse((snap/f).read_text(encoding='utf8'))))
merged=k.parse((k.BASE/'detection_rapide.kicad_sch').read_text(encoding='utf8'))
assert identities(merged)==expected,'Component UUIDs were not preserved'
main=k.parse((k.BASE/'board_safety.kicad_sch').read_text(encoding='utf8'))
files=[str(k.prop(s,'Sheetfile')[2]) for s in k.kids(main,'sheet')]
assert len(files)==5 and files.count('detection_rapide.kicad_sch')==1
assert not(set(sources[1:])&set(files))
rid=str(k.get(main,'uuid')[1]);sheet=next(s for s in k.kids(main,'sheet') if k.prop(s,'Sheetfile')[2]=='detection_rapide.kicad_sch')
path='/'+rid+'/'+str(k.get(sheet,'uuid')[1])
for s in k.kids(merged,'symbol'):
    for project in k.kids(k.get(s,'instances'),'project'):
        for p in k.kids(project,'path'):assert p[1]==path
def erc(p):
    r=json.loads(Path(p).read_text())
    return {(v['type'],v['severity'],tuple(i['uuid'] for i in v['items'])) for s in r['sheets'] for v in s['violations']}
assert erc('tmp/before_merge_fast_erc.json')==erc('tmp/after_merge_fast_erc.json'),'ERC changed'
print(f'PASS: {len(components(a))} physical components, all {len(nets(a))} pin groups and {len(expected)} moved component UUIDs preserved; one combined RF sheet, six active pages, no added ERC violations.')
