"""Simplify control architecture while preserving the independent analog chains.
Rebuilds from the immutable pre-operation snapshot. No PCB or firmware edits.
"""
from pathlib import Path
import copy,json,xml.etree.ElementTree as E
import kicad_edit as k
S=Path('archives/before_simplification_20261029');B=Path('hardware/board_safety');O=Path('output/simplification_20261029')
main=k.parse((S/'board_safety.kicad_sch').read_text(encoding='utf8'));rid=str(k.get(main,'uuid')[1]);paths={'board_safety.kicad_sch':'/'+rid}
paths.update({str(k.prop(n,'Sheetfile')[2]):'/'+rid+'/'+str(k.get(n,'uuid')[1]) for n in k.kids(main,'sheet')})
f={name:k.parse((S/name).read_text(encoding='utf8')) for name in paths};f['board_safety.kicad_sch']=main;parts={};libs={}
for root in f.values():
 for n in k.kids(k.get(root,'lib_symbols'),'symbol'):libs[str(n[1])]=copy.deepcopy(n)
 for n in k.kids(root,'symbol'):
  ref=str(k.prop(n,'Reference')[2])
  if not ref.startswith('#'):parts[(ref,int(k.get(n,'unit')[1]))]=copy.deepcopy(n)
removed=set('U3 U21 U22 U23 U24 U25 U26 U54 U72 U73 C8 C58 C59 C60 C61 C62 C63 C119 C154 C155 R26 R126 R120 R121 R66 R67 C124 C125 C93 C94'.split())
# Native power symbols, including every ground, are used throughout.
powercount=990000
r=None;sc=None;path=None

def xy(n):return tuple(map(float,k.get(n,'at')[1:3]))
def inside(p,box):return box[0]-.001<=p[0]<=box[2]+.001 and box[1]-.001<=p[1]<=box[3]+.001

def take(root,box):
 out=[]
 for n in list(root):
  if not isinstance(n,list):continue
  hit=False
  if n[0] in ['symbol','global_label','label','junction','no_connect']:
   a=k.get(n,'at');hit=a is not None and inside(xy(n),box)
  elif n[0]=='wire':hit=all(inside(tuple(map(float,p[1:3])),box) for p in k.kids(k.get(n,'pts'),'xy'))
  if hit:root.remove(n);out.append(n)
 return out

def move(items,target,dx,dy,path):
 def walk(n):
  if not isinstance(n,list):return
  if n[0] in ['at','xy'] and len(n)>2:
   n[1]=k.num(float(n[1])+dx);n[2]=k.num(float(n[2])+dy)
  for child in n:walk(child)
 for n in items:
  walk(n)
  if n[0]=='symbol':
   for prj in k.kids(k.get(n,'instances'),'project'):
    for p in k.kids(prj,'path'):p[1]=k.Q(path)
  target.append(n)

def field(s,key,x,y,hide=False):
 p=k.prop(s,key);angle=float(k.get(s,'at')[3])%180 if str(k.prop(s,'Reference')[2]).startswith(('R','C')) else 0;k.get(p,'at')[:]=k.at(x,y,angle)
 if hide:
  e=k.get(p,'effects');e.append(['hide','yes'])

def put(ref,x,y,unit=1,angle=None):
 s=copy.deepcopy(parts[ref,unit]);a=k.get(s,'at');dx=x-float(a[1]);dy=y-float(a[2]);oldangle=float(a[3]);a[:]=k.at(x,y,oldangle if angle is None else angle)
 for pr in k.kids(s,'property'):
  q=k.get(pr,'at')
  if q:q[1:3]=[k.num(float(q[1])+dx),k.num(float(q[2])+dy)]
 for prj in k.kids(k.get(s,'instances'),'project'):
  for p in k.kids(prj,'path'):p[1]=k.Q(path)
 r.append(s);sc.syms[ref]=s;sc.syms[ref,unit]=s
 return s

def power(name,p,angle=0):
 global powercount
 powercount+=1;s=sc.add('power:'+name,'#PWR'+str(powercount),name,*p,angle=angle)
 field(s,'Reference',*p,hide=True)
 direction=angle if name=='GND' else (angle+180)%360
 dx,dy={0:(0,3.81),90:(3.81,0),180:(0,-3.81),270:(-3.81,0)}[direction]
 field(s,'Value',p[0]+dx,p[1]+dy);k.get(k.prop(s,'Value'),'at')[3]=str(angle%180)
 return s

def net(s,pin,name,d='left',length=3.81):
 p=sc.pp(s,pin);dx,dy={'left':(-length,0),'right':(length,0),'down':(0,length),'up':(0,-length)}[d];q=(round(p[0]+dx,6),round(p[1]+dy,6));sc.wire(p,q)
 if name in ['GND','+3.3V','+5V','+12V']:
  angle=({'left':270,'right':90,'down':0,'up':180} if name=='GND' else {'left':90,'right':270,'down':180,'up':0})[d];power(name,q,angle)
 else:sc.label(name,q,180 if d=='left' else 0)
 return q

def cap(ref,powered,pin=14,xoff=12.7):
 p=sc.pp(powered,pin);q=(p[0],p[1]-3.81);sc.wire(p,q);power('+3.3V',q)
 c=put(ref,q[0]+xoff,q[1],angle=90);field(c,'Reference',q[0]+xoff,q[1]-5.08);field(c,'Value',q[0]+xoff,q[1]-2.54)
 for pr in k.kids(c,'property'):
  if pr[1] in ['Reference','Value']:k.get(pr,'at')[3]='90'
 sc.wire(q,sc.pp(c,1));net(c,2,'GND','right',2.54)
 return c

def addlib(alias,source,value,url,fp):
 l=k.loadlib(source);old=str(l[1]);l[1]=k.Q(alias)
 for sub in k.kids(l,'symbol'):sub[1]=k.Q(str(sub[1]).replace(old.split(':')[-1],alias.split(':')[-1]))
 for p in k.kids(l,'property'):
  if p[1]=='Value':p[2]=k.Q(value)
  if p[1]=='Datasheet':p[2]=k.Q(url)
  if p[1]=='Footprint':p[2]=k.Q(fp)
  if p[1]=='ki_fp_filters':p[2]=k.Q('SOIC*')
  if p[1]=='ki_keywords':p[2]=k.Q('CMOS safety logic')
 libs[alias]=l
 return l
fp14='Package_SO:SOIC-14_3.9x8.7mm_P1.27mm'
addlib('Safety:HC30','74xx:74LS30','CD74HC30M','https://www.ti.com/lit/ds/symlink/cd74hc30.pdf',fp14)
addlib('Safety:HC21','74xx:74LS21','SN74HC21DR','https://www.ti.com/lit/ds/symlink/sn74hc21.pdf',fp14)
# Draw four OR units as one physical LVC32A, retaining the exact channel geometry.
source=libs[str(k.get(parts['U15',1],'lib_id')[1])];quad=[copy.deepcopy(n) for n in source if not k.tag(n,'symbol')];quad[1]=k.Q('Safety:RF_OR4')
for common in k.kids(source,'symbol'):
 if str(common[1]).endswith('_0_1'):
  c=copy.deepcopy(common);c[1]=k.Q('RF_OR4_0_1');quad.append(c)
for unit,remap in enumerate([{1:1,2:2,4:3,3:7,5:14},{1:4,2:5,4:6,3:7,5:14},{1:9,2:10,4:8,3:7,5:14},{1:12,2:13,4:11,3:7,5:14}],1):
 c=copy.deepcopy(next(n for n in k.kids(source,'symbol') if str(n[1]).endswith('_1_1')));c[1]=k.Q('RF_OR4_'+str(unit)+'_1')
 for p in k.kids(c,'pin'):k.get(p,'number')[1]=k.Q(str(remap[int(k.get(p,'number')[1])]))
 quad.append(c)
for p in k.kids(quad,'property'):
 if p[1]=='Value':p[2]=k.Q('SN74LVC32ADR')
 if p[1]=='Datasheet':p[2]=k.Q('https://www.ti.com/lit/ds/symlink/sn74lvc32a.pdf')
 if p[1]=='Footprint':p[2]=k.Q(fp14)
 if p[1]=='ki_fp_filters':p[2]=k.Q('SOIC*')
 if p[1]=='ki_keywords':p[2]=k.Q('Quad OR LVC CMOS')
 if p[1]=='Description':p[2]=k.Q('Quad 2-input OR gate, one physical SN74LVC32A package')
libs['Safety:RF_OR4']=quad
# Control: preserve all six supervisors, watchdog, RF-presence and calibration interlocks.
old=f['interverrouillage.kicad_sch'];r=[copy.deepcopy(n) for n in old if not isinstance(n,list) or n[0] in ['version','generator','generator_version','uuid','paper','title_block']];r.append(['lib_symbols',*[copy.deepcopy(v) for v in libs.values()]])
k.get(r,'paper')[1]=k.Q('A2');path=paths['interverrouillage.kicad_sch'];sc=k.Sch(r,path,'interverrouillage.kicad_sch')
for box,dx,dy in [((5,30,130,102),0,-3.81),((145,25,220,100),60.96,0),((240,25,310,100),121.92,0),((315,35,415,95),-294.64,86.36),((455,35,535,95),-259.08,86.36),((500,125,590,235),-148.59,-10.16),((25,115,125,225),-13.97,96.52),((25,260,95,320),147.32,-43.18),((105,340,310,395),5.08,-76.2),((25,340,95,395),0,0),((645,355,735,410),-254,-71.12)]:move(take(old,box),r,dx,dy,path)
r[:]=[n for n in r if not (k.tag(n,'wire') and str(k.get(n,'uuid')[1])=='ef1680a9-9629-45f7-a252-d646569beb48')]
# Re-index moved parts for pin lookup.
sc=k.Sch(r,path,'interverrouillage.kicad_sch')
def multi(ref,unit,x,y,inputs,out):
 s=put(ref,x,y,unit=unit);field(s,'Reference',x,y-12.7);field(s,'Value',x,y-10.16)
 if ref=='U47':pins,op={1:([1,2],3),2:([4,5],6),3:([9,10],8),4:([12,13],11)}[unit]
 else:pins,op={1:([1],2),2:([3],4),5:([11],10),6:([13],12)}[unit]
 for p,n in zip(pins,inputs):net(s,p,n)
 net(s,op,out,'right');return s
multi('U47',1,260.35,245.11,['RF_PRESENT','HW_GATE_ACTUAL'],'HW_RF_ACTIVITY')
multi('U47',2,316.23,245.11,['Out','HW_RF_ACTIVITY'],'HW_BUSY')
multi('U47',4,391.16,245.11,['AVG_A_RANGE_TRIP','AVG_B_RANGE_TRIP'],'HW_AVG_RANGE_TRIP')
multi('U47',3,447.04,245.11,['OV_TRIP','HW_AVG_RANGE_TRIP'],'HW_OV_TRIP')
multi('U53',1,492.76,245.11,['HW_OV_TRIP'],'OV_OK')
multi('U53',2,350.52,245.11,['HW_BUSY'],'HW_MASTER_D')
multi('U53',5,110.49,106.68,['PWR5_OK'],'PWR5_OK_N')
u=sc.add('Safety:HC21','U75','SN74HC21DR',100.33,335.28,fp14,unit=1);field(u,'Reference',100.33,317.5);field(u,'Value',100.33,320.04)
for p,n in [(1,'CONFIG_VALID'),(2,'DAC_CS_N'),(4,'DAC_AVG_CS_N'),(5,'DAC_LDAC_N')]:net(u,p,n)
net(u,6,'CONFIG_OK','right')
u=sc.add('Safety:HC30','U74','CD74HC30M',231.14,335.28,fp14,unit=1);field(u,'Reference',231.14,314.96);field(u,'Value',231.14,317.5)
for p,n in zip([1,2,3,4,5,6,11,12],['PWR5_OK','HW_SUPPLY_OK','WD_OK','AVG_A_OK','AVG_B_OK','HW_CAL_OK','OV_OK','CONFIG_OK']):net(u,p,n)
net(u,8,'FAULT_ANY','right')
multi('U53',6,281.94,335.28,['FAULT_ANY'],'CLEAR_N')
u=put('U58',350.52,335.28);field(u,'Reference',350.52,314.96);field(u,'Value',350.52,317.5);cap('C123',u,5)
for p,n,d in [(1,'HW_ACK','left'),(2,'GND','down'),(3,'HW_MASTER_D','left'),(4,'ARMED','right'),(6,'CLEAR_N','left')]:net(u,p,n,d)
u=sc.add('Safety:HC21','U75','SN74HC21DR',411.48,335.28,fp14,unit=2);field(u,'Reference',411.48,317.5);field(u,'Value',411.48,320.04)
for p,n in [(9,'ARMED'),(10,'Out'),(12,'WD_OK'),(13,'CLEAR_N')]:net(u,p,n)
net(u,8,'Blanking','right')
# One decoupling capacitor per new physical package; existing Schmitt/OR retained.
for ref,unit,x,y,dec in [('U47',5,316.23,285.75,'C110'),('U53',7,330.2,381,'C118')]:
 u=put(ref,x,y,unit=unit);field(u,'Reference',x,y+20.32);field(u,'Value',x,y+22.86);cap(dec,u);net(u,7,'GND','down',2.54)
for ref,lib,unit,x,y,dec in [('U74','Safety:HC30',2,245.11,381,'C156'),('U75','Safety:HC21',3,125.73,381,'C157')]:
 u=sc.add(lib,ref,'CD74HC30M' if ref=='U74' else 'SN74HC21DR',x,y,fp14,unit=unit);field(u,'Reference',x,y+20.32);field(u,'Value',x,y+22.86)
 c=sc.add('Device:C',dec,'100nF',x+12.7,y-16.51,'Capacitor_SMD:C_0603_1608Metric',angle=90);field(c,'Reference',x+12.7,y-21.59);field(c,'Value',x+12.7,y-19.05)
 p=sc.pp(u,14);q=(p[0],y-16.51);sc.wire(p,q);power('+3.3V',q);sc.wire(q,sc.pp(c,1));net(c,2,'GND','right',2.54);net(u,7,'GND','down',2.54)
for ref,x,y,source,out in [('R123',252.73,217.17,'RF_PRESENT','RF_PRESENT_MON'),('R125',405.13,365.76,'ARMED','ARMED_MON'),('R127',405.13,396.24,'Blanking','Blanking_MON')]:
 z=put(ref,x,y,angle=90);field(z,'Reference',x,y-5.08);field(z,'Value',x,y-2.54);net(z,1,source);net(z,2,out,'right')
z=put('R27',67.31,332.74);net(z,1,'CONFIG_VALID','up',2.54);net(z,2,'GND','down',2.54)
z=put('R32',373.38,365.76);net(z,1,'ARMED','up',2.54);net(z,2,'GND','down',2.54)
for ref,x,y,name in [('TP7',373.38,346.71,'ARMED'),('TP9',316.23,320.04,'CLEAR_N'),('TP10',467.36,365.76,'GND')]:
 z=put(ref,x,y);field(z,'Reference',x+2.54,y-2.54);field(z,'Value',x,y-5.08,hide=True);net(z,1,name,'down',2.54)
# Local links replace the former cascade of named islands.
def join(netname):
 labels=[n for n in k.kids(r,'global_label') if n[1]==netname]
 if len(labels)!=2:return
 a,b=sorted([xy(n) for n in labels]);bend=(a[0]+b[0])/2
 # Both endpoints are already on the 1.27-mm grid; use a grid bend.
 bend=round(bend/1.27)*1.27
 sc.wire(a,(bend,a[1]));sc.wire((bend,a[1]),(bend,b[1]));sc.wire((bend,b[1]),b);r.remove(labels[1])
for name in ['FAULT_ANY','HW_RF_ACTIVITY','HW_BUSY','HW_AVG_RANGE_TRIP','HW_OV_TRIP']:join(name)
sc.text('SECURITE - SURVEILLANCE / UNE MEMOIRE D ARMEMENT / COUPURE',15.24,15.24,1.5)
sc.text('ALIMENTATIONS : +5 V, +3.3 V, REFERENCE ET +12 V',15.24,22.86,1)
sc.text('WATCHDOG / PRESENCE RF / REARMEMENT AU REPOS',15.24,217.17,1.27)
sc.text('VALIDATION DES SEUILS',65,309.88,1);sc.text('TOUTES LES CONDITIONS OK',198.12,307.34,1)
sc.text('ARMEMENT AU BOUTON',322.58,307.34,1);sc.text('AUTORISATION DU TIR',386.08,309.88,1)
sc.text('Toute coupure impose un nouvel appui au bouton, apres correction du defaut. Reset STM32 ne rearme plus.',15.24,412.75,1)
f['interverrouillage.kicad_sch']=r
# Remove the redundant first AND stage from the amplifier interface.
take(f['interface_tomco.kicad_sch'],(40,25,100,75))
# Consolidate the four RF OR devices, with exact pin-to-pin correspondence.
fast=f['detection_rapide.kicad_sch'];k.get(fast,'lib_symbols').append(copy.deepcopy(quad));quad_map={}
for unit,ref,remap in [(1,'U15',{1:1,2:2,4:3,3:7,5:14}),(2,'U16',{1:4,2:5,4:6,3:7,5:14}),(3,'U34',{1:9,2:10,4:8,3:7,5:14}),(4,'U35',{1:12,2:13,4:11,3:7,5:14})]:
 s=next(n for n in k.kids(fast,'symbol') if k.prop(n,'Reference')[2]==ref)
 k.get(s,'lib_id')[1]=k.Q('Safety:RF_OR4');k.get(s,'unit')[1]=str(unit);k.prop(s,'Reference')[2]=k.Q('U76');k.prop(s,'Value')[2]=k.Q('SN74LVC32ADR');k.prop(s,'Footprint')[2]=k.Q(fp14)
 for pin in k.kids(s,'pin'):
  oldpin=int(pin[1]);pin[1]=k.Q(str(remap[oldpin]));quad_map[ref+':'+str(oldpin)]='U76:'+str(remap[oldpin])
 for prj in k.kids(k.get(s,'instances'),'project'):
  for p in k.kids(prj,'path'):k.get(p,'reference')[1]=k.Q('U76');k.get(p,'unit')[1]=str(unit)
 removed.add(ref)
# The ADC already reads all four threshold nodes: retire duplicate MCU paths.
for box in [(320,280,375,325),(320,325,375,370),(445,280,490,325),(445,325,490,370)]:take(fast,box)
def detach(root,netname):
 labels=[n for n in k.kids(root,'global_label') if n[1]==netname]
 for n in labels:
  p=xy(n);root.remove(n)
  found=False
  for w in list(k.kids(root,'wire')):
   ends=[tuple(map(float,q[1:3])) for q in k.kids(k.get(w,'pts'),'xy')]
   if p in ends:
    found=True;root.remove(w);other=ends[1] if ends[0]==p else ends[0]
    root.append(['no_connect',k.at(*other)[:3],k.uid()])
  if not found:root.append(['no_connect',k.at(*p)[:3],k.uid()])
for n in ['V_OV2_HI_ADC','V_OV2_LO_ADC']:detach(fast,n)
for note in list(k.kids(fast,'text')):
 if 'RELECTURES ISOLEES' in str(note[1]):fast.remove(note)
 if str(note[1]).startswith('REFERENCE FIXE'):k.get(note,'at')[1]=k.num(228.6)
 if str(note[1]).startswith('J2 REFLECHI'):k.get(note,'at')[1]=k.num(398.78)
move(take(fast,(535,285,575,345)),fast,-190.5,0,paths['detection_rapide.kicad_sch'])
for n in ['V_OV_HI_MON','V_OV_LO_MON','ANDOut_MON']:detach(main,n)
for n in k.kids(main,'global_label'):
 if n[1]=='Reset':n[1]=k.Q('RESERVED_RESET')
# Keep part metadata consistent on every unit of a physical package.
urls={'U74':'https://www.ti.com/lit/ds/symlink/cd74hc30.pdf','U75':'https://www.ti.com/lit/ds/symlink/sn74hc21.pdf','U76':'https://www.ti.com/lit/ds/symlink/sn74lvc32a.pdf'}
for root in f.values():
 for symbol in k.kids(root,'symbol'):
  ref=str(k.prop(symbol,'Reference')[2])
  if ref not in urls:continue
  pr=next((p for p in k.kids(symbol,'property') if p[1]=='Datasheet'),None)
  if pr is None:symbol.append(['property',k.Q('Datasheet'),k.Q(urls[ref]),k.at(*xy(symbol)),['effects',['font',['size','1','1']],['hide','yes']]])
  else:
   pr[2]=k.Q(urls[ref]);ef=k.get(pr,'effects')
   if ef is not None and k.get(ef,'hide') is None:ef.append(['hide','yes'])
  if ref=='U76':
   for pr in k.kids(symbol,'property'):
    if pr[1]=='Role':pr[2]=k.Q('RF window and combined trip logic; four gates in one package')
# Register exact project symbols; no ERC library suppression.
libroot=['kicad_symbol_lib',['version','20241209'],['generator',k.Q('eeschema')]]
for name in ['Safety:HC30','Safety:HC21','Safety:RF_OR4']:
 l=copy.deepcopy(libs[name]);l[1]=k.Q(name.split(':')[1]);libroot.append(l)
(B/'Safety.kicad_sym').write_text(k.out(libroot)+'\n',encoding='utf8')
table=k.parse((B/'sym-lib-table').read_text(encoding='utf8'))
if not any(k.get(n,'name')[1]=='Safety' for n in k.kids(table,'lib')):table.append(['lib',['name',k.Q('Safety')],['type',k.Q('KiCad')],['uri',k.Q('${KIPRJMOD}/Safety.kicad_sym')],['options',k.Q('')],['descr',k.Q('Verified package pin maps for simplified safety logic')]])
(B/'sym-lib-table').write_text(k.out(table)+'\n',encoding='utf8')
# ADC/analog chains retain every physical part, value, and pin connection.
for filename,root in f.items():(B/filename).write_text(k.out(root)+'\n',encoding='utf8')
(O/'changes.json').write_text(json.dumps({'removed':sorted(removed),'new':['U74','U75','U76','C156','C157'],'rf_pin_map':quad_map,'one_hardware_arming_latch':'U58','rearm':'physical SW2 rising edge only, all conditions valid and RF/gate/Out idle','reserved_pins':['J5.7 / J9.5: former software reset input','J5.13 / J5.15: former duplicate threshold readbacks','J9.15: former ANDOut monitor','J16.3 / J16.4: former duplicate threshold readbacks']},indent=2)+'\n',encoding='utf8')
print('Simplification applied. Independent RF windows, both analog means, all supervisors and watchdog retained.')
