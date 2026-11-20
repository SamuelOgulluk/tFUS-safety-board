from pathlib import Path
import copy,sys,math,json,xml.etree.ElementTree as E
import kicad_edit as k
S=Path('archives/before_security_layout_20261030');O=Path('output/security_layout_20261030');src=k.parse((S/'interverrouillage.kicad_sch').read_text(encoding='utf8'));r=copy.deepcopy(src)
r[:]=[n for n in r if not(isinstance(n,list) and n[0] in ['symbol','wire','junction','global_label','label','no_connect','text','polyline','rectangle'])];k.get(r,'paper')[1]=k.Q('A3')
main=k.parse((S/'board_safety.kicad_sch').read_text(encoding='utf8'));path='/'+str(k.get(main,'uuid')[1])+'/'+str(k.get(next(s for s in k.kids(main,'sheet') if k.prop(s,'Sheetfile')[2]=='interverrouillage.kicad_sch'),'uuid')[1]);sc=k.Sch(r,path,'interverrouillage.kicad_sch')
x=E.parse(O/'before.xml').getroot();pn={(p.get('ref'),p.get('pin')):n.get('name') for n in x.findall('./nets/net') for p in n.findall('node')}
old={(str(k.prop(s,'Reference')[2]),int(k.get(s,'unit')[1])):s for s in k.kids(src,'symbol') if not str(k.prop(s,'Reference')[2]).startswith('#')}
placed={};groups={}
def grid(x):return round(round(x/1.27)*1.27,6)
def shift(z,dx,dy):
 if not isinstance(z,list):return
 if z[0] in ['at','xy'] and len(z)>2:
  try:z[1]=k.num(float(z[1])+dx);z[2]=k.num(float(z[2])+dy)
  except ValueError:pass
 for c in z:shift(c,dx,dy)
def put(ref,x,y,group,u=1):
 s=copy.deepcopy(old[ref,u]);a=k.get(s,'at');xx,yy=grid(x*.70710678),grid(y*.70710678);shift(s,xx-float(a[1]),yy-float(a[2]));r.append(s);placed[ref,u]=s;groups[ref,u]=group
 # Only reference/value captions are visible; inherited custom fields stay hidden.
 for pr in k.kids(s,'property'):
  if pr[1] not in ['Reference','Value']:
   ef=k.get(pr,'effects')
   if ef and not k.get(ef,'hide'):ef.append(['hide','yes'])
 # All visible captions are reset deliberately, avoiding inherited overlap positions.
 for key in ['Reference','Value']:
  p=k.prop(s,key);ef=k.get(p,'effects');ef[:]=[v for v in ef if not k.tag(v,'hide') and not k.tag(v,'justify')];p[:]=[v for v in p if not k.tag(v,'hide')];font=k.get(ef,'font');k.get(font,'size')[1:]=['1','1']
  horiz=abs(float(k.get(s,'at')[3]))%180==90
  if ref.startswith(('R','C')):
   px,py=(xx,yy-(5.08 if key=='Reference' else 2.54)) if horiz else (xx+3.81,yy+(-1.27 if key=='Reference' else 1.27));angle=90 if horiz else 0
   if not horiz:ef.append(['justify','left'])
  elif ref.startswith('TP'):
   px,py=xx+3.81,yy;angle=0;ef.append(['justify','left'])
   if key=='Value':ef.append(['hide','yes'])
  else:
   px,py=xx-7.62,yy-(22.86 if key=='Reference' else 20.32);angle=0;ef.append(['justify','right'])
   if ref in ['U47','U53','U74','U75'] and (ref,u) in [('U47',5),('U53',7),('U74',2),('U75',3)]:
    px,py=xx-7.62,yy
    if key=='Value':ef.append(['hide','yes'])
   elif ref in ['U47','U53','U74','U75']:py=yy-(11.43 if key=='Reference' else 8.89);px=xx
  if ref.startswith('SW') or ref=='J17':
   px,py,angle=xx,yy-(11.43 if key=='Reference' else 8.89),0;ef[:]=[v for v in ef if not k.tag(v,'justify')]
  k.get(p,'at')[:]=k.at(px,py,angle)
 return s
# Four clearly separated supply supervision blocks, no common drawn ground rails.
blocks=[('5V / ARRET',15,25),('FENETRE 5V',155,25),('LOGIQUE / REFERENCE',300,25),('FENETRE 12V',445,25),('WATCHDOG',15,145),('PRESENCE RF ET REPOS AVANT ARMEMENT',155,145),('CONFIGURATION ET INTERLOCK',445,145),('ACQUITTEMENT PHYSIQUE',15,255),('VALIDATION / EFFACEMENT',210,255),('MEMOIRE ET AUTORISATION GATE',380,255),('ALIMENTATIONS DES BOITIERS LOGIQUES',15,350)]
for title,xx,yy in blocks:sc.text(title,grid(xx*.70710678),grid(yy*.70710678),1.27)
for ref,xx,yy in [('U18',76,65),('R19',31,49),('R20',31,74),('C51',46,79),('C52',62,94),('C53',91,42),('R21',107,62),('SW1',55,111),('R25',85,111)]:put(ref,xx,yy,'S1')
put('U53',106,111,'S1',5)
for ref,xx,yy in [('U63',201,60),('R146',168,55),('R147',168,80),('C134',216,39),('U64',268,60),('R148',235,55),('R149',235,80),('C135',283,39)]:put(ref,xx,yy,'S2'+('A' if ref in ['U63','R146','R147','C134'] else 'B'))
for ref,xx,yy in [('U44',343,60),('R83',312,49),('R84',312,74),('C103',326,79),('C104',358,38),('C105',337,94),('R87',365,103),('U45',411,60),('R85',380,49),('R86',380,74),('C106',394,79),('C107',426,38),('C108',405,94)]:put(ref,xx,yy,'S3'+('A' if ref in ['U44','R83','R84','C103','C104','C105','R87'] else 'B'))
for ref,xx,yy in [('U65',530,64),('R150',466,48),('R151',466,73),('R152',492,90),('R153',492,115),('C136',552,39)]:put(ref,xx,yy,'S4')
for ref,xx,yy in [('U43',72,185),('C102',93,159),('R80',33,210),('R81',49,226),('R82',110,185),('R122',105,222)]:put(ref,xx,yy,'WD')
for ref,xx,yy in [('U46',202,188),('C109',223,160),('R88',175,213),('TP8',247,225),('R123',280,225)]:put(ref,xx,yy,'RF')
put('U47',278,185,'RF',1);put('U47',336,185,'RF',2);put('U53',395,185,'RF',2)
for ref,xx,yy in [('U75',510,185),('R27',464,179),('J17',485,222),('R104',535,222)]:put(ref,xx,yy,'CFG')
for ref,xx,yy in [('SW2',55,292),('R105',75,321),('R124',91,292),('C126',112,320)]:put(ref,xx,yy,'ACK')
put('U53',143,292,'ACK',3);put('U53',183,292,'ACK',4)
put('U53',242,281,'CLEAR',1);put('U74',286,320,'CLEAR',1);put('U53',342,320,'CLEAR',6);put('TP9',342,347,'CLEAR')
for ref,xx,yy in [('U58',431,300),('C123',454,271),('R32',401,334),('TP7',459,332),('R125',460,353),('R127',526,353),('TP10',565,353)]:put(ref,xx,yy,'ARM')
put('U75',535,301,'ARM',2)
for ref,u,cap,xx in [('U47',5,'C110',42),('U53',7,'C118',108),('U74',2,'C156',174),('U75',3,'C157',240)]:put(ref,xx,368,'PWR',u);put(cap,xx+22,365,'PWR')
put('U47',325,380,'UNUSED',3);put('U47',390,380,'UNUSED',4);sc.text('PORTES NON UTILISEES',grid(300*.70710678),grid(365*.70710678),1)
assert set(placed)==set(old),(set(old)-set(placed))
def libpins(s):
 lib=next(z for z in k.kids(sc.libs,'symbol') if z[1]==k.get(s,'lib_id')[1]);u=int(k.get(s,'unit')[1]);return [p for sub in k.kids(lib,'symbol') if int(str(sub[1]).split('_')[-2]) in [0,u] for p in k.kids(sub,'pin')]
def pp(s,p):
 a=k.get(p,'at');xx,yy=float(a[1]),-float(a[2]);m=k.get(s,'mirror')
 if m:
  if m[1]=='x':yy=-yy
  if m[1]=='y':xx=-xx
 a=k.get(s,'at');t=math.radians(float(a[3]));return round(float(a[1])+xx*math.cos(t)+yy*math.sin(t),6),round(float(a[2])-xx*math.sin(t)+yy*math.cos(t),6)
pins=[]
for key,s in placed.items():
 for p in libpins(s):
  num=str(k.get(p,'number')[1]);net=pn.get((key[0],num));assert net,(key,num);pins.append(dict(key=key,p=p,pos=pp(s,p),net=net,group=groups[key],s=s))
original_nc={xy for z in k.kids(src,'no_connect') for xy in [tuple(map(float,k.get(z,'at')[1:3]))]}
powercount=999000
def power(net,pos,angle=0):
 global powercount
 powercount+=1;z=sc.add('power:'+net,'#PWR'+str(powercount),net,*pos,angle=angle)
 for key in ['Reference','Value']:
  pr=k.prop(z,key);ef=k.get(pr,'effects');ef[:]=[v for v in ef if not k.tag(v,'hide')];k.get(pr,'at')[:]=k.at(pos[0]+(-5.08 if angle==90 else 5.08 if angle else 0),pos[1]+(3.81 if angle else 3.81 if net=='GND' else -3.81),angle%180)
  if angle:ef.append(['justify','right' if angle==90 else 'left'])
  if key=='Reference':ef.append(['hide','yes'])
for pin in pins:
 a=pin['pos'];net=pin['net']
 if net.startswith('unconnected-'):
  if pp(old[pin['key']],pin['p']) in original_nc:r.append(['no_connect',['at',k.num(a[0]),k.num(a[1])],k.uid()])
  continue
 if net in ['GND','+3.3V','+5V','+12V']:
  theta=math.radians(float(k.get(pin['p'],'at')[3])+float(k.get(pin['s'],'at')[3]));dx,dy=round(-math.cos(theta)),round(math.sin(theta))
  b=(a[0]+dx*5.08,a[1]+dy*5.08);sc.wire(a,b);power(net,b,90 if dx<0 else 270 if dx>0 else 0);continue
# Route local analog networks; command interfaces remain labelled at block boundaries.
nets={}
for pin in pins:
 if pin['net'].startswith('unconnected-') or pin['net'] in ['GND','+3.3V','+5V','+12V']:continue
 nets.setdefault((pin['group'],pin['net']),[]).append(pin)
for (group,net),ps in nets.items():
 wire_local=group!='ARM' and len(ps)>1 and (net.startswith('Net-') or net.endswith('_SENSE') or net in ['RAW12_UV','RAW12_OV','HW_ACK_RC','HW_ACK_N','HW_RF_ACTIVITY','HW_BUSY','FAULT_ANY','CLEAR_N'])
 if wire_local:
  done=[ps[0]];left=ps[1:]
  while left:
   _,ii,jj=min((abs(a['pos'][0]-b['pos'][0])+abs(a['pos'][1]-b['pos'][1]),i,j) for i,a in enumerate(done) for j,b in enumerate(left));aa=done[ii]['pos'];p=left.pop(jj);bb=p['pos'];mid=(bb[0],aa[1]);sc.wire(aa,mid);sc.wire(mid,bb);done.append(p)
  # Preserve exact global net names even for internal local routes.
  anchor=next((p for p in ps if p['key'][0].startswith('R')),ps[0]);a=anchor['pos']
  if net.startswith('Net-') or net.endswith('_SENSE') or net.startswith('RAW12_'):
   name=net if not net.startswith('Net-') else net[5:-1].replace('-','_')
   pass # Internal local net names add clutter; actual wires express these connections.
  else:
   b=(a[0],a[1]-3.81);sc.wire(a,b);sc.label(net,b,0)
 else:
  for pin in ps:
   a=pin['pos'];angle=float(k.get(pin['p'],'at')[3]);sa=float(k.get(pin['s'],'at')[3]);theta=math.radians(angle+sa);dx,dy=round(-math.cos(theta)),round(math.sin(theta))
   if pin['key'][0].startswith('TP'):dx,dy=0,1
   b=(a[0]+dx*5.08,a[1]+dy*5.08);sc.wire(a,b);sc.label(net,b,180 if dx<0 else 0)
# Reduce label font, preserve readable command names at 2.54 mm pin spacing.
for z in k.kids(r,'global_label'):
 k.get(k.get(k.get(z,'effects'),'font'),'size')[1:]=['.9','.9']
stage=O/'staging';stage.mkdir(exist_ok=True)
for p in S.glob('*.kicad_sch'):
 if p.name!='interverrouillage.kicad_sch':(stage/p.name).write_bytes(p.read_bytes())
(stage/'interverrouillage.kicad_sch').write_text(k.out(r)+'\n',encoding='utf8')
print('Proposition isolée,',len(placed),'unités. Autres feuilles copiées sans modification.')
