"""Replace ground signal labels and distributed ground rails by local power:GND."""
from pathlib import Path
import copy,json,math,xml.etree.ElementTree as E
import kicad_edit as k
B=Path('hardware/board_safety');S=Path('archives/before_local_gnd_20261029')
main=k.parse((S/'board_safety.kicad_sch').read_text(encoding='utf8'));rid=str(k.get(main,'uuid')[1])
paths={'board_safety.kicad_sch':'/'+rid}
paths.update({str(k.prop(n,'Sheetfile')[2]):'/'+rid+'/'+str(k.get(n,'uuid')[1]) for n in k.kids(main,'sheet')})
netroot=E.parse(S/'netlist.xml').getroot();ground=next(n for n in netroot.findall('./nets/net') if n.get('name')=='GND')
gpins={(n.get('ref'),n.get('pin')) for n in ground.findall('node')}
count=980000;stats=[]
def xy(n):return tuple(map(float,k.get(n,'at')[1:3]))
def on(p,a,b):
 return abs((p[0]-a[0])*(b[1]-a[1])-(p[1]-a[1])*(b[0]-a[0]))<1e-5 and min(a[0],b[0])-1e-5<=p[0]<=max(a[0],b[0])+1e-5 and min(a[1],b[1])-1e-5<=p[1]<=max(a[1],b[1])+1e-5
for filename,path in paths.items():
 r=k.parse((S/filename).read_text(encoding='utf8'));sc=k.Sch(r,path,filename)
 template=next(n for n in k.kids(r,'symbol') if k.get(n,'lib_id')[1]=='power:GND' and float(k.get(n,'at')[3])==0)
 wires=k.kids(r,'wire');segments=[[tuple(map(float,q[1:3])) for q in k.kids(k.get(w,'pts'),'xy')] for w in wires]
 junctions={xy(n) for n in k.kids(r,'junction')}
 parent=list(range(len(wires)))
 def find(i):
  while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
  return i
 for i,(a,b) in enumerate(segments):
  for j in range(i):
   c,d=segments[j]
   if set([a,b]) & set([c,d]) or any(on(p,a,b) and on(p,c,d) for p in junctions):parent[find(i)]=find(j)
 groups={}
 for i in range(len(wires)):groups.setdefault(find(i),[]).append(i)
 markers=[n for n in k.kids(r,'symbol') if k.get(n,'lib_id')[1]=='power:GND']+[n for key in ['global_label','label'] for n in k.kids(r,key) if n[1]=='GND']
 def in_group(p,ids):return any(p in segments[i] or p in junctions and on(p,*segments[i]) for i in ids)
 remove=set();pins=[];selected=[]
 for ids in groups.values():
  pts=[p for i in ids for p in segments[i]]
  if not any(in_group(xy(n),ids) for n in markers):continue
  if max(max(p[d] for p in pts)-min(p[d] for p in pts) for d in [0,1])<=12.7+1e-5:continue
  hits=[]
  for sym in k.kids(r,'symbol'):
   ref=str(k.prop(sym,'Reference')[2]);libid=str(k.get(sym,'lib_id')[1])
   if libid=='power:GND':continue
   for pin in k.kids(sym,'pin'):
    if (ref,str(pin[1])) not in gpins and libid!='power:PWR_FLAG':continue
    p=sc.pp(sym,pin[1])
    if in_group(p,ids):hits.append((sym,p))
  if not hits:continue
  selected.append(ids);remove.update(id(wires[i]) for i in ids);pins.extend(hits)
  remove.update(id(n) for n in markers if in_group(xy(n),ids))
  remove.update(id(n) for n in k.kids(r,'junction') if in_group(xy(n),ids))
 r[:]=[n for n in r if id(n) not in remove]
 added=set()
 def add_ground(p,direction=(0,1),stub=0):
  global count
  dx,dy=direction;q=(round(p[0]+stub*dx,6),round(p[1]+stub*dy,6))
  if q in added:return
  added.add(q);count+=1;ref='#PWR'+str(count)
  n=copy.deepcopy(template);k.get(n,'at')[1:]=[k.num(q[0]),k.num(q[1]),str({(0,1):0,(1,0):90,(0,-1):180,(-1,0):270}[direction])]
  k.get(n,'uuid')[1]=k.Q(str(k.uid()[1]))
  for pr in k.kids(n,'property'):
   k.get(pr,'at')[1:]=[k.num(q[0]),k.num(q[1]),'0']
   if pr[1]=='Reference':pr[2]=k.Q(ref)
   if pr[1]=='Value':
    pr[2]=k.Q('GND');k.get(pr,'at')[3]='90' if direction==(0,-1) else '0';k.get(pr,'at')[1:3]=[k.num(q[0]+3.81*dx),k.num(q[1]+3.81*dy)]
  for pin in k.kids(n,'pin'):k.get(pin,'uuid')[1]=k.Q(str(k.uid()[1]))
  k.get(n,'instances')[:]=['instances',['project',k.Q('board_safety'),['path',k.Q(path),['reference',k.Q(ref)],['unit','1']]]]
  r.append(n)
  if stub:sc.wire(p,q)
 for sym,p in pins:
  c=xy(sym);dx,dy=p[0]-c[0],p[1]-c[1]
  direction=(1 if dx>0 else -1,0) if abs(dx)>abs(dy) else (0,1 if dy>=0 else -1)
  add_ground(p,direction,1.27)
 labels=[n for key in ['global_label','label'] for n in k.kids(r,key) if n[1]=='GND']
 for n in labels:
  p=xy(n);direction=(0,1)
  for w in k.kids(r,'wire'):
   a,b=[tuple(map(float,q[1:3])) for q in k.kids(k.get(w,'pts'),'xy')]
   if p in [a,b]:
    other=b if p==a else a;dx,dy=p[0]-other[0],p[1]-other[1]
    direction=(1 if dx>0 else -1,0) if abs(dx)>abs(dy) else (0,1 if dy>=0 else -1);break
  r.remove(n);add_ground(p,direction)
 # Keep the RMS signal visibly clear of an unrelated local ground symbol.
 if filename=='rms_measurement.kicad_sch':
  for w in list(k.kids(r,'wire')):
   ends=[tuple(map(float,q[1:3])) for q in k.kids(k.get(w,'pts'),'xy')]
   if set(ends)=={(102.87,76.2),(160.02,76.2)}:
    r.remove(w)
    pts=[(102.87,76.2),(102.87,72.39),(153.67,72.39),(153.67,76.2),(160.02,76.2)]
    for a,b in zip(pts,pts[1:]):sc.wire(a,b)
 (B/filename).write_text(k.out(r)+'\n',encoding='utf8')
 stats.append({'sheet':filename,'ground_rails_replaced':len(selected),'rail_wires_removed':sum(len(x) for x in selected),'labels_replaced':len(labels),'ground_symbols_added':len(added)})
print(json.dumps(stats,indent=2))
Path('output/gnd_local_20261029/modifications.json').write_text(json.dumps(stats,indent=2)+'\n',encoding='utf8')
