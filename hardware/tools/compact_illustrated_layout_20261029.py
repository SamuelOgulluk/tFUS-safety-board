"""Layout only, from the frozen 356-component revision. Preserve exact pin partitions."""
from pathlib import Path
import copy,json,xml.etree.ElementTree as E,math
import kicad_edit as k
S=Path('archives/before_illustrated_layout_20261029');B=Path('hardware/board_safety');O=Path('output/guide_carte')
main=k.parse((S/'board_safety.kicad_sch').read_text(encoding='utf8'));rid=str(k.get(main,'uuid')[1]);paths={'board_safety.kicad_sch':'/'+rid};paths.update({str(k.prop(n,'Sheetfile')[2]):'/'+rid+'/'+str(k.get(n,'uuid')[1]) for n in k.kids(main,'sheet')});f={n:k.parse((S/n).read_text(encoding='utf8')) for n in paths};f['board_safety.kicad_sch']=main
xml=E.parse(S/'netlist.xml').getroot();pn={(n.get('ref'),n.get('pin')):net.get('name') for net in xml.findall('./nets/net') for n in net.findall('node')}
def xy(n):return tuple(map(float,k.get(n,'at')[1:3]))
def within(p,b):return b[0]-.001<=p[0]<=b[2]+.001 and b[1]-.001<=p[1]<=b[3]+.001

def shift(n,dx,dy):
 def rec(a):
  if not isinstance(a,list):return
  if a[0] in ['at','xy','start','end'] and len(a)>2:
   try:a[1]=k.num(float(a[1])+dx);a[2]=k.num(float(a[2])+dy)
   except ValueError:pass
  for c in a:rec(c)
 rec(n)

def transform(root,regions):
 def delta(p):
  for b,dx,dy in regions:
   if within(p,b):return dx,dy
  return 0,0
 for n in list(root):
  if not isinstance(n,list):continue
  if n[0] in ['symbol','global_label','label','junction','no_connect']:
   dx,dy=delta(xy(n));shift(n,dx,dy)
  elif n[0]=='wire':
   pts=k.kids(k.get(n,'pts'),'xy');out=[]
   for q in pts:
    p=tuple(map(float,q[1:3]));dx,dy=delta(p);out.append((round(p[0]+dx,6),round(p[1]+dy,6)))
   if out[0]==out[1]:root.remove(n);continue
   pts[0][1:]=list(map(k.num,out[0]));pts[1][1:]=list(map(k.num,out[1]))
   if out[0][0]!=out[1][0] and out[0][1]!=out[1][1]:
    # Preserve endpoint identity, with a simple orthogonal corner.
    mid=(out[1][0],out[0][1]);pts[1][1:]=list(map(k.num,mid));k.Sch(root,'','').wire(mid,out[1])

def pp(sc,s,p):
 lib=next(n for n in k.kids(sc.libs,'symbol') if n[1]==k.get(s,'lib_id')[1]);unit=int(k.get(s,'unit')[1]);pin=next(pn for sub in k.kids(lib,'symbol') if int(str(sub[1]).split('_')[-2]) in [0,unit] for pn in k.kids(sub,'pin') if str(k.get(pn,'number')[1])==str(p));q=k.get(pin,'at');x=float(q[1]);y=-float(q[2]);m=k.get(s,'mirror')
 if m:
  if m[1]=='y':x=-x
  if m[1]=='x':y=-y
 a=k.get(s,'at');t=math.radians(float(a[3]));return round(float(a[1])+x*math.cos(t)+y*math.sin(t),6),round(float(a[2])-x*math.sin(t)+y*math.cos(t),6)

def sym(root,ref,unit=1):return next(n for n in k.kids(root,'symbol') if k.prop(n,'Reference')[2]==ref and int(k.get(n,'unit')[1])==unit)
def erase_net(root,name):
 sc=k.Sch(root,'','');seeds=set()
 for s in k.kids(root,'symbol'):
  ref=str(k.prop(s,'Reference')[2])
  for pin in k.kids(s,'pin'):
   if pn.get((ref,str(pin[1])))==name:seeds.add(pp(sc,s,pin[1]))
 for n in k.kids(root,'global_label'):
  if n[1]==name:seeds.add(xy(n))
 wires=k.kids(root,'wire');edges=[tuple(tuple(map(float,q[1:3])) for q in k.kids(k.get(w,'pts'),'xy')) for w in wires];used=set();changed=True
 while changed:
  changed=False
  for i,(a,b) in enumerate(edges):
   if i not in used and (a in seeds or b in seeds):used.add(i);seeds.update([a,b]);changed=True
 root[:]=[n for n in root if id(n) not in {id(wires[i]) for i in used}]
 for n in list(root):
  if (k.tag(n,'global_label') and n[1]==name) or (k.tag(n,'junction') and xy(n) in seeds):root.remove(n)

transform(main,[((140,40,158,80),-20.32,-26.67),((15,100,45,130),20.32,0)])
# RMS: fold both DAC blocks below their measurement paths, shorten the B row,
# and bring J2 back into the remaining lower-left area. A1 -> A2.
r=f['mesures_rms.kicad_sch'];sc=k.Sch(r,paths['mesures_rms.kicad_sch'],'mesures_rms.kicad_sch')
for name in ['AVG_J1_LIMIT','AVG_B_LIMIT']:erase_net(r,name)
transform(r,[((345,140,370,153),-113.03,-57.15),((345,154,370,170),-40.64,-45.72),((345,350,370,364),-113.03,-90.17),((345,365,370,382),-40.64,-78.74),((540,118,561,148),-304.8,35.56),((540,328,561,360),-304.8,2.54),((535,35,680,153),-304.8,104.14),((535,245,680,363),-304.8,71.12),((145,450,215,510),-38.1,-247.65),((25,445,144,540),0,-139.7),((25,235,525,435),0,-33.02)])
sc=k.Sch(r,paths['mesures_rms.kicad_sch'],'mesures_rms.kicad_sch')
# The local threshold networks are rejoined using short wires in their new area.
for dac,ra,rb,rr,cmp,netname in [('U60','R134','R135','R133','U51','AVG_J1_LIMIT'),('U69','R158','R159','R157','U68','AVG_B_LIMIT')]:
 points=[pp(sc,sym(r,ra),2),pp(sc,sym(r,rb),1),pp(sc,sym(r,rr),2)];hub=(points[0][0],pp(sc,sym(r,rr),2)[1])
 for p in points:sc.wire(p,(p[0],hub[1]));sc.wire((p[0],hub[1]),hub)
 sc.dot(hub);sc.label(netname,hub)
 c=sym(r,cmp,1);p=pp(sc,c,3);q=(p[0]-3.81,p[1]);sc.wire(p,q);sc.label(netname,q,180)
# Remove a redundant RF detour while preserving the common J1 take-off.
erase_net(r,'RF_J1');sc=k.Sch(r,paths['mesures_rms.kicad_sch'],'mesures_rms.kicad_sch')
a=pp(sc,sym(r,'J1'),1);b=pp(sc,sym(r,'C18'),1);c=pp(sc,sym(r,'R6'),1);d=pp(sc,sym(r,'C146'),1)
sc.wire(a,b);sc.dot(c);sc.wire(b,(b[0],59.69));sc.wire((b[0],59.69),(22.86,59.69));sc.wire((22.86,59.69),(22.86,d[1]));sc.wire((22.86,d[1]),d);sc.label('RF_J1',(22.86,59.69))
k.get(r,'paper')[1]=k.Q('A2')

# ADC: eight compact rows, with input filters close to the ADC. A2 -> A3.
r=f['monitoring_adc.kicad_sch']
for ch in range(8):erase_net(r,'ADC_CH'+str(ch))
rows=[(48.26,45.72,(15,15,130,66.03)),(88.9,71.12,(15,66.04,130,110.48)),(129.54,96.52,(15,110.49,130,150)),(170.18,121.92,(15,150.01,130,190.49)),(210.82,147.32,(15,190.5,130,231.13)),(251.46,172.72,(15,231.14,130,269.23)),(292.1,215.9,(15,269.24,130,312.41)),(332.74,254,(15,312.42,130,367))]
regions=[]
for old,new,box in rows:
 regions.append((box,0,new-old));regions.append(((190,box[1],250,box[3]),-63.5,new-old))
regions.extend([((350,285,480,360),-101.6,-96.52),((330,110,480,280),-101.6,-69.85)])
transform(r,regions);sc=k.Sch(r,paths['monitoring_adc.kicad_sch'],'monitoring_adc.kicad_sch')
for ch,(old,y,box),spine in zip(range(8),rows,[220.98,213.36,205.74,198.12,187.96,195.58,203.2,210.82]):
 ref='R'+str([40,41,42,43,44,45,46,47][ch]);capref='C'+str([66,67,68,69,70,71,72,73][ch]);tpref='TP'+str(17+ch)
 a=pp(sc,sym(r,ref),2);b=pp(sc,sym(r,capref),1);c=pp(sc,sym(r,tpref),1);dest=pp(sc,sym(r,'U28'),ch+1);hub=(b[0],a[1])
 sc.wire(a,hub);sc.wire(hub,b);sc.wire(hub,(c[0],hub[1]));sc.wire((c[0],hub[1]),c);sc.dot(hub);sc.label('ADC_CH'+str(ch),hub)
 sc.wire(hub,(spine,hub[1]));sc.wire((spine,hub[1]),(spine,dest[1]));sc.wire((spine,dest[1]),dest)
k.get(r,'paper')[1]=k.Q('A3')

# Interface: remove long detours, align coax input/output, place SSR driver here.
it=f['interface_tomco.kicad_sch'];ctrl=f['interverrouillage.kicad_sch']
# Extract the unchanged SSR driver including local grounds and monitoring wires.
def take(root,box):
 out=[]
 for n in list(root):
  if not isinstance(n,list):continue
  yes=n[0] in ['symbol','global_label','label','junction','no_connect'] and within(xy(n),box)
  if n[0]=='wire':yes=all(within(tuple(map(float,q[1:3])),box) for q in k.kids(k.get(n,'pts'),'xy'))
  if yes:root.remove(n);out.append(n)
 return out
qgroup=take(ctrl,(390,275,480,330.2))
# The driver rectangle must contain only Q1/R33/R34; preserve nearby logic.
allowed={'Q1','R33','R34'};picked={str(k.prop(s,'Reference')[2]) for s in qgroup if k.tag(s,'symbol') and not str(k.prop(s,'Reference')[2]).startswith('#')}
assert picked==allowed,picked
for name in ['TXgateIn','TXgateOut','TOMCO_AUX5','StatusIn','StatusOut']:erase_net(it,name)
transform(it,[((30,90,70,115),0,-50.8),((230,90,275,115),0,-50.8),((0,125,125,190),0,-43.18),((140,125,215,195),0,-43.18),((40,195,125,245),0,-48.26),((125,205,185,275),-30.48,-66.04),((225,210,275,275),0,-97.79)])
# Merge the exact embedded MOSFET definition and move the native driver intact.
libnames={str(l[1]) for l in k.kids(k.get(it,'lib_symbols'),'symbol')}
for l in k.kids(k.get(ctrl,'lib_symbols'),'symbol'):
 if str(l[1]) not in libnames:k.get(it,'lib_symbols').append(copy.deepcopy(l));libnames.add(str(l[1]))
for n in qgroup:
 shift(n,-309.88,-193.04)
 if k.tag(n,'symbol'):
  for prj in k.kids(k.get(n,'instances'),'project'):
   for p in k.kids(prj,'path'):p[1]=k.Q(paths['interface_tomco.kicad_sch'])
 it.append(n)
# Flip only the drawing of J6, to make its signal leave to the right.
j6=sym(it,'J6');j6.append(['mirror','y'])
sc=k.Sch(it,paths['interface_tomco.kicad_sch'],'interface_tomco.kicad_sch')
def P(ref,p):return pp(sc,sym(it,ref),p)
def W(*pts):
 for a,b in zip(pts,pts[1:]):assert a[0]==b[0] or a[1]==b[1],(a,b);sc.wire(a,b)
a=P('J6',1);b=P('U27',1);c=P('R36',1);W(a,(110.49,a[1]),(110.49,b[1]),b);W((c[0],b[1]),c);sc.dot((c[0],b[1]));sc.label('TXgateIn',a)
a=P('R35',2);b=P('J7',1);c=P('R37',1);W(a,b);W((c[0],b[1]),c);sc.dot((c[0],b[1]));sc.label('TXgateOut',a)
for netname,ref,pin,jref,jpin,bend in [('StatusIn','U5','11','J8','1',226.06),('StatusOut','U5','14','J8','2',219.71)]:
 a=P(ref,pin);b=P(jref,jpin);W(a,(bend,a[1]),(bend,b[1]),b);sc.label(netname,a)
a=P('U4','11');b=P('J13',1);W(a,(109.22,a[1]),(109.22,158.75),(b[0],158.75),b);sc.label('TOMCO_AUX5',a)
for key,yy in [('Reference',93.98),('Value',96.52)]:k.get(k.prop(sym(it,'Q1'),key),'at')[:]=k.at(139.7,yy)
k.get(it,'paper')[1]=k.Q('A4')

# Rebuild only the inter-block digital links after packing: short named stubs
# avoid routing an old long detour through a newly adjacent functional block.
control_nets=set('PWR5_OK HW_SUPPLY_OK WD_OK HW_CAL_OK WD Out CONFIG_VALID DAC_CS_N DAC_AVG_CS_N DAC_LDAC_N RF_EVENTS RF_PRESENT AVG_A_OK AVG_B_OK AVG_A_RANGE_TRIP AVG_B_RANGE_TRIP HW_AVG_RANGE_TRIP OV_TRIP HW_OV_TRIP OV_OK HW_RF_ACTIVITY HW_BUSY HW_MASTER_D FAULT_ANY CLEAR_N ARMED Blanking PWR5_OK_N CONFIG_OK HW_ACK_RC HW_ACK_N HW_ACK WD_OK_MON RF_PRESENT_MON ARMED_MON Blanking_MON'.split())
for name in control_nets:erase_net(ctrl,name)
# Security: three compact columns of supply monitors, followed by the decision path.
# Detailed exceptions precede the broad regions; all moves stay on the 1.27 mm grid.
regions=[
 ((220,260,240,275),2.54,-66.04),
 ((90,94,135,118),0,-22.86),
 ((240,205,275,225),-12.7,-68.58), # RF-present telemetry resistor
 ((40,285,90,315),43.18,-96.52), # WDO telemetry below its watchdog
 ((300,270,345,315),-146.05,-17.78), # OR power unit -> x170 / y268
 ((315,350,355,410),-125.73,-113.03), # Schmitt power -> x204 / y268
 ((230,350,280,410),-5.08,-113.03), # NAND power -> x240 / y268
 ((110,350,155,410),148.59,-113.03), # AND power -> x274 / y268
 ((385,350,430,385),-170.18,-86.36), # ARMED observation
 ((385,385,430,410),-170.18,-129.54), # permit observation
 ((360,350,385,385),-269.24,-100.33), # ARMED pull-down
 ((355,338,390,350),-22.86,-110.49), # ARMED test point
 ((300,308,330,328),-5.08,-104.14), # clear test point
 ((450,350,485,385),-185.42,-129.54), # local GND point
 ((25,340,95,395),105.41,-231.14), # calibration connector
 ((115,270,145,315),-83.82,-39.37), # acknowledge button and pull-down
 ((150,270,195,315),-83.82,-39.37), # acknowledge R/C
 ((205,265,245,300),-88.9,-39.37), # first acknowledge inverter
 ((260,265,300,300),-109.22,-39.37), # second inverter
 ((245,230,280,260),-7.62,-60.96),
 ((300,230,335,260),-16.51,-60.96),
 ((335,230,370,260),-16.51,-60.96),
 ((375,230,415,260),-246.38,-60.96), # average rail faults -> x145
 ((430,230,470,260),-302.26,-30.48), # combined trip -> x145,y214
 ((480,230,515,260),-302.26,-30.48), # trip inversion -> x190,y214
 ((85,310,120,350),25.4,-185.42), # configuration checker
 ((55,315,80,350),43.18,-185.42), # configuration pull-down
 ((215,305,250,350),13.97,-110.49), # central NAND -> x245,y225
 ((270,315,300,350),-2.54,-110.49), # clear inverter -> x279,y225
 ((330,305,385,358),-20.32,-110.49), # armed latch -> x330,y225
 ((398,305,440,350),-38.1,-110.49), # fire permission -> x373,y225
 ((10,205,125,310),0,-60.96), # window watchdog
 ((165,225,240,285),0,-60.96), # RF-presence one-shot
 ((5,25,135,100),0,-7.62),
 ((190,25,285,105),-16.51,-7.62),
 ((345,25,440,110),-33.02,-7.62),
 ((5,120,120,190),15.24,-38.1),
 ((185,120,285,190),-16.51,-38.1),
 ((350,115,445,220),-33.02,-38.1)
]
transform(ctrl,regions);k.get(ctrl,'paper')[1]=k.Q('A3')
sc=k.Sch(ctrl,paths['interverrouillage.kicad_sch'],'interverrouillage.kicad_sch')
for s in k.kids(ctrl,'symbol'):
 ref=str(k.prop(s,'Reference')[2]);centre=xy(s)
 if ref.startswith('#'):continue
 for p in k.kids(s,'pin'):
  name=pn.get((ref,str(p[1])))
  if name not in control_nets:continue
  a=pp(sc,s,p[1]);lib=next(n for n in k.kids(sc.libs,'symbol') if n[1]==k.get(s,'lib_id')[1]);unit=int(k.get(s,'unit')[1]);lp=next(q for sub in k.kids(lib,'symbol') if int(str(sub[1]).split('_')[-2]) in [0,unit] for q in k.kids(sub,'pin') if str(k.get(q,'number')[1])==str(p[1]));ang=math.radians(float(k.get(lp,'at')[3]));dx,dy=-math.cos(ang),math.sin(ang);theta=math.radians(float(k.get(s,'at')[3]));dx,dy=dx*math.cos(theta)+dy*math.sin(theta),-dx*math.sin(theta)+dy*math.cos(theta);d=(round(dx),round(dy))
  if ref.startswith('TP'):d=(0,1)
  b=(round(a[0]+2.54*d[0],6),round(a[1]+2.54*d[1],6));sc.wire(a,b);sc.label(name,b,180 if d[0]<0 else 90 if d[1]<0 else 270 if d[1]>0 else 0)
# Power units repeat circuit identifiers: keep their supply pins and local caps,
# hide repeated name/value text to prevent clutter at the bottom edge.
for s in k.kids(ctrl,'symbol'):
 if (str(k.prop(s,'Reference')[2]),int(k.get(s,'unit')[1])) in [('U47',5),('U53',7),('U74',2),('U75',3)]:
  for key in ['Reference','Value']:
   ef=k.get(k.prop(s,key),'effects')
   if k.get(ef,'hide') is None:ef.append(['hide','yes'])


# Local supply cluster, rebuilt from the same physical units and capacitors.
# This avoids carrying long supply detours or repeating power-unit captions.
sc=k.Sch(ctrl,paths['interverrouillage.kicad_sch'],'interverrouillage.kicad_sch')
powerparts=[('U47',5,'C110',200.66),('U53',7,'C118',226.06),('U74',2,'C156',251.46),('U75',3,'C157',276.86)]
seeds=set()
for ref,unit,cap,x in powerparts:
 for ss in [sym(ctrl,ref,unit),sym(ctrl,cap)]:
  for p in k.kids(ss,'pin'):seeds.add(pp(sc,ss,p[1]))
wires=k.kids(ctrl,'wire');edges=[tuple(tuple(map(float,q[1:3])) for q in k.kids(k.get(w,'pts'),'xy')) for w in wires];used=set();changed=True
while changed:
 changed=False
 for i,(a,b) in enumerate(edges):
  if i not in used and (a in seeds or b in seeds):used.add(i);seeds.update([a,b]);changed=True
ctrl[:]=[n for n in ctrl if id(n) not in {id(wires[i]) for i in used}]
for n in list(ctrl):
 if k.tag(n,'symbol') and str(k.get(n,'lib_id')[1]).startswith('power:') and xy(n) in seeds:ctrl.remove(n)
 if k.tag(n,'junction') and xy(n) in seeds:ctrl.remove(n)
powerid=997000
def pw(root,name,p,angle=0):
 global powerid
 powerid+=1;ss=k.Sch(root,'','');path=paths['interverrouillage.kicad_sch'];ss.path=path
 z=ss.add('power:'+name,'#PWR'+str(powerid),name,*p,angle=angle)
 for key in ['Reference','Value']:
  pr=k.prop(z,key);k.get(pr,'at')[:]=k.at(*p)
  if key=='Reference':k.get(pr,'effects').append(['hide','yes'])
 if name=='GND':vx,vy={0:(0,3.81),90:(3.81,0),180:(0,-3.81),270:(-3.81,0)}[angle]
 else:vx,vy=0,-3.81
 k.get(k.prop(z,'Value'),'at')[:]=k.at(p[0]+vx,p[1]+vy,angle%180)
 return z
for ref,unit,cap,x in powerparts:
 z=sym(ctrl,ref,unit);old=xy(z);shift(z,x-old[0],262.89-old[1]);c=sym(ctrl,cap);old=xy(c);shift(c,x+12.7-old[0],246.38-old[1])
 for key,yy in [('Reference',241.3),('Value',243.84)]:k.get(k.prop(c,key),'at')[:]=k.at(x+12.7,yy,90)
 p=pp(sc,z,14);q=(x,246.38);sc.wire(p,q);pw(ctrl,'+3.3V',q);sc.wire(q,pp(sc,c,1));g=pp(sc,c,2);qg=(g[0]+2.54,g[1]);sc.wire(g,qg);pw(ctrl,'GND',qg,90)
 g=pp(sc,z,7);qg=(g[0],g[1]+2.54);sc.wire(g,qg);pw(ctrl,'GND',qg)
# Replace the old shared ground detour between the latch and its test point.
sc=k.Sch(ctrl,paths['interverrouillage.kicad_sch'],'interverrouillage.kicad_sch');seeds={pp(sc,sym(ctrl,'U58'),2),pp(sc,sym(ctrl,'TP10'),1)};wires=k.kids(ctrl,'wire');edges=[tuple(tuple(map(float,q[1:3])) for q in k.kids(k.get(w,'pts'),'xy')) for w in wires];used=set();changed=True
while changed:
 changed=False
 for i,(a,b) in enumerate(edges):
  if i not in used and (a in seeds or b in seeds):used.add(i);seeds.update([a,b]);changed=True
ctrl[:]=[n for n in ctrl if id(n) not in {id(wires[i]) for i in used}]
for n in list(ctrl):
 if k.tag(n,'symbol') and k.get(n,'lib_id')[1]=='power:GND' and xy(n) in seeds:ctrl.remove(n)
 if k.tag(n,'junction') and xy(n) in seeds:ctrl.remove(n)
for ref,pin in [('U58',2),('TP10',1)]:
 g=pp(sc,sym(ctrl,ref),pin);qg=(g[0],g[1]+2.54);sc.wire(g,qg);pw(ctrl,'GND',qg)
# Keep status resistors and pull-downs out of the acknowledge RC and power units.
for ref,target in [('R125',(350.52,195.58)),('R127',(283.21,205.74)),('R32',(312.42,233.68))]:
 # Their signal nets have only local named stubs; move their small two-terminal cell.
 z=sym(ctrl,ref);old=xy(z);dx,dy=target[0]-old[0],target[1]-old[1]
 box=(old[0]-10.16,old[1]-10.16,old[0]+15.24,old[1]+10.16)
 # Move just this resistor, its endpoint labels and the two explicit stubs.
 endpoints={pp(sc,z,1),pp(sc,z,2)};owned=[]
 for n in list(ctrl):
  if n is z:owned.append(n);ctrl.remove(n)
  elif k.tag(n,'wire'):
   ps=[tuple(map(float,q[1:3])) for q in k.kids(k.get(n,'pts'),'xy')]
   if any(p in endpoints for p in ps):owned.append(n);ctrl.remove(n);endpoints.update(ps)
 for n in list(ctrl):
  if n[0] in ['global_label','label','junction'] and xy(n) in endpoints:owned.append(n);ctrl.remove(n)
  elif k.tag(n,'symbol') and str(k.get(n,'lib_id')[1]).startswith('power:') and xy(n) in endpoints:owned.append(n);ctrl.remove(n)
 for n in owned:shift(n,dx,dy);ctrl.append(n)

# Put the two chip-select pull-ups beside their DAC inputs, clear of trims.
for ref,target in [('R132',(260.35,158.75)),('R156',(260.35,336.55))]:
 root=f['mesures_rms.kicad_sch'];ss=k.Sch(root,paths['mesures_rms.kicad_sch'],'mesures_rms.kicad_sch');z=sym(root,ref);old=xy(z);ends={pp(ss,z,1),pp(ss,z,2)};owned=[z];root.remove(z)
 for n in list(root):
  if k.tag(n,'wire'):
   ps=[tuple(map(float,q[1:3])) for q in k.kids(k.get(n,'pts'),'xy')]
   if any(p in ends for p in ps):owned.append(n);root.remove(n);ends.update(ps)
 for n in list(root):
  if (n[0] in ['global_label','label','junction'] and xy(n) in ends) or (k.tag(n,'symbol') and str(k.get(n,'lib_id')[1]).startswith('power:') and xy(n) in ends):owned.append(n);root.remove(n)
 for n in owned:shift(n,target[0]-old[0],target[1]-old[1]);root.append(n)
# Power-unit references identify the actual package without repeating its long name.
for ref,unit,cap,x in powerparts:
 z=sym(ctrl,ref,unit);pr=k.prop(z,'Reference');pr[:]=[v for v in pr if not k.tag(v,'hide')];ef=k.get(pr,'effects');ef[:]=[v for v in ef if not k.tag(v,'hide')];k.get(pr,'at')[:]=k.at(x-7.62,260.35)
# Drop obsolete free-floating notes and add concise native zone headings.
heads={
 'mesures_rms.kicad_sch':[(15.24,15.24,'MESURE RMS ET MOYENNE J1 - DEUX CHAINES INDEPENDANTES'),(25.4,27.94,'J1 / A'),(25.4,205.74,'J1 / B'),(25.4,310,'J2 / RMS'),(252.73,139.7,'SEUIL A'),(252.73,317.5,'SEUIL B')],
 'monitoring_adc.kicad_sch':[(15.24,15.24,'ACQUISITION - HUIT VOIES VERS LE STM32')],
 'interverrouillage.kicad_sch':[(15.24,15.24,'SECURITE - SURVEILLANCES / VALIDATION / ARMEMENT'),(15.24,156.21,'WATCHDOG'),(245.11,156.21,'ACTIVITE RF / GATE'),(215.9,194.31,'DEFAUTS ET ARMEMENT')],
 'interface_tomco.kicad_sch':[(15.24,15.24,'INTERFACE AMPLI - GATE / SHUTDOWN / STATUS'),(15.24,90.17,'AUTORISATION DES CONTACTS ET INTERFACE ISOLEE')]
}
for filename,notes in heads.items():
 root=f[filename];root[:]=[n for n in root if not k.tag(n,'text')];sc=k.Sch(root,paths[filename],filename)
 for x,y,text in notes:sc.text(text,x,y,1.27 if y<20 else 1)
# Annotate ADC rows without changing any signals.
r=f['monitoring_adc.kicad_sch'];sc=k.Sch(r,paths['monitoring_adc.kicad_sch'],'monitoring_adc.kicad_sch')
for ch,y in enumerate([45.72,71.12,96.52,121.92,147.32,172.72,215.9,254]):sc.text('CH'+str(ch),15.24,y-10.16,1)
# Keep the long output-capacitor value clear of the feedback divider.
z=sym(main,'C13')
for key in ['Reference','Value']:
 pr=k.prop(z,key);k.get(pr,'at')[1]=k.num(114.3)
 ef=k.get(pr,'effects');ef[:]=[v for v in ef if not k.tag(v,'justify')];ef.append(['justify','right'])
# Final readability pass: adjacent stages use actual wires rather than paired labels.
sc=k.Sch(ctrl,paths['interverrouillage.kicad_sch'],'interverrouillage.kicad_sch')
for net,src,sp,su,dst,dp,du in [('HW_RF_ACTIVITY','U47',3,1,'U47',5,2),('HW_BUSY','U47',6,2,'U53',3,2),('HW_OV_TRIP','U47',8,3,'U53',1,1),('FAULT_ANY','U74',8,1,'U53',13,6),('HW_ACK_N','U53',6,3,'U53',9,4)]:
 erase_net(ctrl,net);a=pp(sc,sym(ctrl,src,su),sp);b=pp(sc,sym(ctrl,dst,du),dp);mid=(round(round((a[0]+b[0])/2/1.27)*1.27,6),a[1]);sc.wire(a,mid)
 if a[1]!=b[1]:sc.wire(mid,(mid[0],b[1]));sc.wire((mid[0],b[1]),b)
 else:sc.wire(mid,b)
 q=(mid[0],mid[1]-3.81);sc.wire(mid,q);sc.dot(mid);sc.label(net,q)
# Relocate the CLEAR test point below its inverter and keep short stub topology.
z=sym(ctrl,'TP9');old=pp(sc,z,1);owned=[z]
for n in list(ctrl):
 if k.tag(n,'wire'):
  ps=[tuple(map(float,q[1:3])) for q in k.kids(k.get(n,'pts'),'xy')]
  if old in ps:
   owned.append(n)
   for p0 in ps:
    owned.extend(a for a in k.kids(ctrl,'global_label') if xy(a)==p0)
for n in owned:shift(n,-17.78,21.59)
# Horizontal test-point labels keep their text clear of latch inputs.
for z in k.kids(ctrl,'symbol'):
 if not str(k.prop(z,'Reference')[2]).startswith('TP'):continue
 a=pp(sc,z,1)
 for wire in k.kids(ctrl,'wire'):
  ps=[tuple(map(float,q[1:3])) for q in k.kids(k.get(wire,'pts'),'xy')]
  if a not in ps:continue
  for lab in k.kids(ctrl,'global_label'):
   if xy(lab) in ps:k.get(lab,'at')[3]='0'
z=sym(ctrl,'R32');a=pp(sc,z,1)
for wire in k.kids(ctrl,'wire'):
 ps=[tuple(map(float,q[1:3])) for q in k.kids(k.get(wire,'pts'),'xy')]
 if a in ps:
  for lab in k.kids(ctrl,'global_label'):
   if xy(lab) in ps:
    k.get(lab,'at')[3]='180';ef=k.get(lab,'effects');ef[:]=[v for v in ef if not k.tag(v,'justify')];ef.append(['justify','right'])
# Move package captions clear of their supply symbols.
for root,refs in [(ctrl,['U58','U63','U64','U65','U43']),(it,['U27'])]:
 for ref in refs:
  z=sym(root,ref)
  for key in ['Reference','Value']:
   pr=k.prop(z,key);k.get(pr,'at')[1]=k.num(float(k.get(pr,'at')[1])-7.62);ef=k.get(pr,'effects');ef[:]=[a for a in ef if not k.tag(a,'justify')];ef.append(['justify','right'])
# A test point has one visible reference; its adjacent net label supplies the name.
for root in f.values():
 for z in k.kids(root,'symbol'):
  if str(k.prop(z,'Reference')[2]).startswith('TP'):
   pr=k.prop(z,'Value');ef=k.get(pr,'effects')
   if not k.get(ef,'hide'):ef.append(['hide','yes'])

# The power units identify their package; repeated part names obscure rail labels.
for ref in ['U61','U71']:
 z=sym(f['mesures_rms.kicad_sch'],ref,3);k.get(k.prop(z,'Value'),'effects').append(['hide','yes'])
 pr=k.prop(z,'Reference');k.get(pr,'at')[1]=k.num(float(k.get(pr,'at')[1])-7.62)
# Native sheet names remain readable and stable.
for name,root in f.items():(B/name).write_text(k.out(root)+'\n',encoding='utf8')
print('Compact layout written: RMS A2; ADC/security A3; amplifier A4. Electrical checks required.')
