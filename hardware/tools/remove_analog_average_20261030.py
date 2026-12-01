from pathlib import Path
import sys,copy,json,shutil,math,xml.etree.ElementTree as E
import kicad_edit as k
from guide_carte_content import GROUPS
B=Path('hardware/board_safety');S=Path('archives/before_stm32_average_20261030');S.mkdir(exist_ok=True);O=Path('output/stm32_average_20261030');O.mkdir(exist_ok=True)
names=['board_safety','mesures_rms','detection_rapide','interverrouillage','interface_tomco','monitoring_adc']
for name in names:
 p=B/(name+'.kicad_sch');q=S/p.name
 if not q.exists():shutil.copy2(p,q)
if not (S/'netlist.xml').exists():shutil.copy2('output/guide_carte/netlist.xml',S/'netlist.xml')
f={n:k.parse((S/(n+'.kicad_sch')).read_text(encoding='utf8')) for n in names};main=f['board_safety'];rid=str(k.get(main,'uuid')[1]);paths={'board_safety':'/'+rid}
paths.update({str(k.prop(z,'Sheetfile')[2]).replace('.kicad_sch',''):'/'+rid+'/'+str(k.get(z,'uuid')[1]) for z in k.kids(main,'sheet')})
remove=set()
for g in GROUPS:
 if (g['sheet']==1 and g['code'] not in ['M01A','M02A','M09','M10']) or g['code']=='P04':remove.update(t.split('@')[0] for t in g['refs'])
# These nets disappear; U74's spare conditions and U75's obsolete DAC-CS condition are tied valid.
dropnets=set('AVG_A_OK AVG_B_OK AVG_A_RANGE_TRIP AVG_B_RANGE_TRIP HW_AVG_RANGE_TRIP HW_OV_TRIP DAC_AVG_CS_N'.split())
dropnets.update('RMS_NULL_A_WIPER RMS_NULL_B_WIPER ZERO_A_WIPER ZERO_B_WIPER'.split())
x=E.parse(S/'netlist.xml').getroot();pn={(p.get('ref'),p.get('pin')):n.get('name') for n in x.findall('./nets/net') for p in n.findall('node')}
def xy(z):return tuple(map(float,k.get(z,'at')[1:3]))
def pp(r,s,p):
 sc=k.Sch(r,'','');lib=next(l for l in k.kids(sc.libs,'symbol') if l[1]==k.get(s,'lib_id')[1]);u=int(k.get(s,'unit')[1]);pin=next((p0 for sub in k.kids(lib,'symbol') if int(str(sub[1]).split('_')[-2]) in [0,u] for p0 in k.kids(sub,'pin') if str(k.get(p0,'number')[1])==str(p)),None)
 if pin is None:return None
 a=k.get(pin,'at');xx=float(a[1]);yy=-float(a[2]);m=k.get(s,'mirror')
 if m:
  if m[1]=='y':xx=-xx
  if m[1]=='x':yy=-yy
 a=k.get(s,'at');t=math.radians(float(a[3]));return round(float(a[1])+xx*math.cos(t)+yy*math.sin(t),6),round(float(a[2])-xx*math.sin(t)+yy*math.cos(t),6)
def actualpins(r,s):
 lib=next(l for l in k.kids(k.get(r,'lib_symbols'),'symbol') if l[1]==k.get(s,'lib_id')[1]);u=int(k.get(s,'unit')[1])
 return [['pin',str(k.get(p,'number')[1])] for sub in k.kids(lib,'symbol') if int(str(sub[1]).split('_')[-2]) in [0,u] for p in k.kids(sub,'pin')]
def prune(r):
 wires=k.kids(r,'wire');edges=[tuple(tuple(map(float,p[1:3])) for p in k.kids(k.get(w,'pts'),'xy')) for w in wires];adj={}
 for i,(a,b) in enumerate(edges):adj.setdefault(a,[]).append((b,i));adj.setdefault(b,[]).append((a,i))
 keptpins=set();oldpins={};removedpins=set()
 for s in k.kids(r,'symbol'):
  ref=str(k.prop(s,'Reference')[2]);u=int(k.get(s,'unit')[1])
  if ref.startswith('#'):continue
  for p in actualpins(r,s):
   pos=pp(r,s,p[1])
   if pos is None:continue
   net=pn.get((ref,str(p[1])));oldpins.setdefault(pos,set()).add(net)
   if ref in remove or net in dropnets or (ref=='U47' and u in [3,4]):removedpins.add(pos)
   if ref not in remove and net not in dropnets and not(ref=='U47' and u in [3,4]):keptpins.add(pos)
 labels=k.kids(r,'global_label')+k.kids(r,'label');powers=[s for s in k.kids(r,'symbol') if str(k.prop(s,'Reference')[2]).startswith('#')]
 removedpins.update(xy(l) for l in labels if l[1] in dropnets)
 keepedges=set();keepnodes=set(keptpins);seen=set()
 for start in adj:
  if start in seen:continue
  nodes={start};todo=[start];ei=set()
  while todo:
   a=todo.pop();seen.add(a)
   for b,j in adj[a]:
    ei.add(j)
    if b not in nodes:nodes.add(b);todo.append(b)
  pins=nodes&keptpins
  if not (nodes&removedpins):
   keepedges.update(ei);keepnodes.update(nodes);continue
  if not pins:continue
  terms=set(pins)
  for l in labels:
   pos=xy(l)
   if pos in nodes and l[1] not in dropnets and min(math.dist(pos,p) for p in pins)<30:terms.add(pos)
  for p in powers:
   if xy(p) in nodes:terms.add(xy(p))
  active=set(ei);changed=True
  while changed:
   changed=False;degree={}
   for j in active:
    for a in edges[j]:degree[a]=degree.get(a,0)+1
   leaves={p for p,d in degree.items() if d==1 and p not in terms}
   for j in list(active):
    if set(edges[j])&leaves:active.remove(j);changed=True
  keepedges.update(active);keepnodes.update(p for j in active for p in edges[j])
 # Retain labels attached in the middle of unchanged wires.
 for lab in labels:
  q=xy(lab)
  for j in keepedges:
   a,b=edges[j]
   if min(a[0],b[0])<=q[0]<=max(a[0],b[0]) and min(a[1],b[1])<=q[1]<=max(a[1],b[1]) and abs((q[0]-a[0])*(b[1]-a[1])-(q[1]-a[1])*(b[0]-a[0]))<.00001:keepnodes.add(q)
 r[:]=[z for z in r if not(k.tag(z,'wire') and id(z) not in {id(wires[j]) for j in keepedges}) and not(z in labels and (xy(z) not in keepnodes or z[1] in dropnets)) and not(z in powers and xy(z) not in keepnodes) and not(k.tag(z,'junction') and xy(z) not in keepnodes) and not(k.tag(z,'symbol') and str(k.prop(z,'Reference')[2]) in remove)]
 # No-connect markers belonging to removed devices are no longer meaningful.
 pinsleft={pp(r,s,p[1]) for s in k.kids(r,'symbol') if not str(k.prop(s,'Reference')[2]).startswith('#') for p in actualpins(r,s)}
 r[:]=[z for z in r if not(k.tag(z,'no_connect') and xy(z) not in pinsleft)]
for n in ['board_safety','mesures_rms','interverrouillage','detection_rapide']:prune(f[n])
# Reconnect changed control pins explicitly.
r=f['interverrouillage'];sc=k.Sch(r,paths['interverrouillage'],'interverrouillage.kicad_sch')
def sym(ref,u=1):return next(z for z in k.kids(r,'symbol') if k.prop(z,'Reference')[2]==ref and int(k.get(z,'unit')[1])==u)
pwc=998100
def supply(ref,p,u=1):
 global pwc
 a=pp(r,sym(ref,u),p);pwc+=1;z=sc.add('power:+3.3V','#PWR'+str(pwc),'+3.3V',*a);k.prop(z,'Reference').append(['hide','yes']);pr=k.prop(z,'Value');k.get(pr,'at')[:]=k.at(a[0],a[1]-3.81)
for p in [4,5]:supply('U74',p)
supply('U75',4)
a=pp(r,sym('U53',1),1);b=(a[0]-5.08,a[1]);sc.wire(a,b);sc.label('OV_TRIP',b,180)
for u,ins,out in [(3,[9,10],8),(4,[12,13],11)]:
 for p in ins:
  a=pp(r,sym('U47',u),p);pwc+=1;z=sc.add('power:GND','#PWR'+str(pwc),'GND',*a,angle=90);k.prop(z,'Reference').append(['hide','yes']);k.get(k.prop(z,'Value'),'at')[:]=k.at(a[0]-3.81,a[1],0)
 sc.nc(sym('U47',u),out)
# J16/1 no longer drives mean DACs.
r=f['detection_rapide'];sc=k.Sch(r,paths['detection_rapide'],'detection_rapide.kicad_sch');j=next(s for s in k.kids(r,'symbol') if k.prop(s,'Reference')[2]=='J16');sc.nc(j,1)
# Pack the two RMS channels next to each other on A4.
def shift(z,dx,dy):
 if not isinstance(z,list):return
 if z[0] in ['at','xy','start','end'] and len(z)>2:
  try:z[1]=k.num(float(z[1])+dx);z[2]=k.num(float(z[2])+dy)
  except ValueError:pass
 for t in z:shift(t,dx,dy)
r=f['mesures_rms'];r[:]=[z for z in r if not k.tag(z,'text')]
for z in r:
 if not isinstance(z,list):continue
 if z[0] in ['symbol','global_label','label','junction','no_connect']:
  a=xy(z)
  if a[1]>290:shift(z,139.7,-280.67)
  elif a[1]>120:shift(z,0,-82.55)
 elif z[0]=='wire':
  ps=k.kids(k.get(z,'pts'),'xy');ys=[float(p[2]) for p in ps]
  if min(ys)>290:shift(z,139.7,-280.67)
  elif min(ys)>120 and max(ys)<290:shift(z,0,-82.55)
k.get(r,'paper')[1]=k.Q('A4');sc=k.Sch(r,paths['mesures_rms'],'mesures_rms.kicad_sch');sc.text('DEUX MESURES RMS - J1 INCIDENT / J2 REFLECHI',15.24,15.24);sc.text('Moyennes de puissance : futur firmware STM32, sans protection moyenne autonome.',15.24,120.65,1)
# Replace obsolete page headings; retain independent instantaneous protection.
r=f['interverrouillage']
for z in k.kids(r,'text'):
 if 'DEFAUTS ET ARMEMENT' in z[1]:z[1]=k.Q('DEFAUT RF ET ARMEMENT')
stage=O/'staging';stage.mkdir(exist_ok=True)
for n,r in f.items():(stage/(n+'.kicad_sch')).write_text(k.out(r)+'\n',encoding='utf8')
(O/'changes.json').write_text(json.dumps({'removed':sorted(remove),'removed_count':len(remove),'mean_protection':'future STM32 firmware only','unused_U74_inputs_tied_high':[4,5],'unused_U75_input_tied_high':4,'U53A_input':'OV_TRIP','unused_U47_units':[3,4]},indent=2),encoding='utf8')
print('Removed',len(remove),'components:',sorted(remove))
