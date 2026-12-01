from pathlib import Path
import sys,copy,re,xml.etree.ElementTree as E
sys.path.insert(0,'hardware/tools');import kicad_edit as k
src=Path('hardware/tools/preroute_cleanup_20261103.py').read_text(encoding='utf8');exec(src[src.index('def spans'):src.index('roots=')])
x=E.parse('~/AppData/Local/Temp/safety_cleanup.xml').getroot();comps={c.attrib['ref']:c for c in x.find('components')};nets={(n.attrib['ref'],n.attrib['pin']):net.attrib['name'] for net in x.find('nets') for n in net}
p=Path('hardware/board_safety/board_safety.kicad_pcb');r=k.parse(p.read_text(encoding='utf8'));old=copy.deepcopy(r);removed=[]
for f in list(k.kids(r,'footprint')):
 ref=str(k.prop(f,'Reference')[2])
 if ref in ['U5','D2','J8','J3','J17','R104','D61','D62']:r.remove(f);removed.append(ref);continue
 if ref not in comps:continue
 k.prop(f,'Value')[2]=k.Q(comps[ref].findtext('value'))
 for pad in k.kids(f,'pad'):
  name=nets.get((ref,str(pad[1])))
  if not name:continue
  net=k.get(pad,'net')
  if net:net[:]=['net',k.Q(name)]
  else:pad.append(['net',k.Q(name)])
refs={str(k.prop(f,'Reference')[2]) for f in k.kids(r,'footprint')};missing=sorted(set(comps)-refs);base=Path('C:/Program Files/KiCad/10.0/share/kicad/footprints')
for i,ref in enumerate(missing):
 c=comps[ref];lib,name=c.findtext('footprint').split(':',1);f=k.parse((base/(lib+'.pretty')/(name+'.kicad_mod')).read_text(encoding='utf8'));f[1]=k.Q(lib+':'+name)
 f.append(k.uid());f.append(k.at(300+10*i,285));f.append(['path',k.Q(c.find('sheetpath').attrib['tstamps']+'/'+c.findtext('tstamps'))]);k.prop(f,'Reference')[2]=k.Q(ref);k.prop(f,'Value')[2]=k.Q(c.findtext('value'))
 for pad in k.kids(f,'pad'):
  name=nets.get((ref,str(pad[1])))
  if name:pad.append(['net',k.Q(name)])
 r.append(f)
# Footprint pad changes and removals only: all pre-existing positions and tracks stay unchanged.
assert k.kids(r,'segment')==k.kids(old,'segment')
for f in k.kids(r,'footprint'):
 ref=str(k.prop(f,'Reference')[2]);prev=next((z for z in k.kids(old,'footprint') if k.prop(z,'Reference')[2]==ref),None)
 if prev:assert k.get(f,'at')==k.get(prev,'at'),ref
save(p,old,r)
print('Removed',removed,'Added',missing)
