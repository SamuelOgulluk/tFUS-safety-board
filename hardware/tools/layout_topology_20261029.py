"""Layout-only reorganisation around the future PCB signal-flow zones."""
from pathlib import Path
import copy,json
import kicad_edit as k
S=Path('archives/before_topology_20261029');B=Path('hardware/board_safety');names=['board_safety.kicad_sch','mesures_rms.kicad_sch','interverrouillage.kicad_sch','detection_rapide.kicad_sch','monitoring_adc.kicad_sch','interface_tomco.kicad_sch']
f={n:k.parse((S/n).read_text(encoding='utf8')) for n in names};main=f[names[0]];rid=str(k.get(main,'uuid')[1]);paths={str(k.prop(s,'Sheetfile')[2]):'/'+rid+'/'+str(k.get(s,'uuid')[1]) for s in k.kids(main,'sheet')}
rms=f[names[1]];ctrl=f[names[2]]
# Carry exact embedded definitions, without changing any symbol or footprint.
libs={str(s[1]):copy.deepcopy(s) for r in f.values() for s in k.kids(k.get(r,'lib_symbols'),'symbol')}
k.get(rms,'lib_symbols')[:]=['lib_symbols',*libs.values()]
def inside(pt,b):return b[0]-.001<=float(pt[1])<=b[2]+.001 and b[1]-.001<=float(pt[2])<=b[3]+.001
def take(root,box):
 out=[]
 for n in list(root):
  if not isinstance(n,list):continue
  ok=False
  if n[0] in ['symbol','global_label','label','junction','no_connect']:
   a=k.get(n,'at');ok=a is not None and inside(a,box)
  elif n[0]=='wire':ok=all(inside(p,box) for p in k.kids(k.get(n,'pts'),'xy'))
  if ok:root.remove(n);out.append(n)
 return out

def move(items,target,dx,dy,path):
 def walk(n):
  if not isinstance(n,list):return
  if n[0] in ['at','xy','start','end'] and len(n)>2:
   try:n[1]=k.num(float(n[1])+dx);n[2]=k.num(float(n[2])+dy)
   except ValueError:pass
  for c in n:walk(c)
 for n in items:
  walk(n)
  if n[0]=='symbol':
   for project in k.kids(k.get(n,'instances'),'project'):
    for p in k.kids(project,'path'):p[1]=k.Q(path)
  target.append(n)
# Complete analog lanes: coax -> detector -> squarer -> 10s filter -> comparator.
a=take(rms,(25,30,130,110));b=take(rms,(320,30,410,110));j2=take(rms,(160,30,275,110));enable=take(rms,(190,115,265,160))
ma=take(ctrl,(15,350,560,485));mb=take(ctrl,(15,600,560,745));ta=take(ctrl,(585,705,720,815));tb=take(ctrl,(720,705,840,815))
# Remove annotations belonging to the former scattered arrangement.
rms[:]=[n for n in rms if not k.tag(n,'text')]
ctrl[:]=[n for n in ctrl if not (k.tag(n,'text') and (350<float(k.get(n,'at')[2])<485 or float(k.get(n,'at')[2])>=580))]
k.get(rms,'paper')[1]=k.Q('A1');k.get(ctrl,'paper')[1]=k.Q('A1')
move(a,rms,0,0,paths[names[1]]);move(ma,rms,127,-316.23,paths[names[1]])
move(b,rms,-279.4,210.82,paths[names[1]]);move(mb,rms,127,-359.41,paths[names[1]])
move(ta,rms,-444.5,-558.8,paths[names[1]]);move(tb,rms,-574.04,-347.98,paths[names[1]])
move(j2,rms,-139.7,420.37,paths[names[1]]);move(enable,rms,-45.72,342.9,paths[names[1]])
# The two new combining gates belong to the digital shutdown zone.
g1=take(ctrl,(600,630,665,685));g2=take(ctrl,(720,630,790,685));move(g1,ctrl,0,-240.03,paths[names[2]]);move(g2,ctrl,0,-240.03,paths[names[2]])
sc=k.Sch(rms,paths[names[1]],names[1])
def labs(net):return [n for n in k.kids(rms,'global_label') if n[1]==net]
def xy(n):return tuple(map(float,k.get(n,'at')[1:3]))
def wire(*pts):
 for x,y in zip(pts,pts[1:]):
  assert x[0]==y[0] or x[1]==y[1],(x,y)
  sc.wire(x,y)
# Explicit detector-to-multiplier connections, with a visible fan-out to X/Y.
for name in ['VRMS_J1_RAW','VRMS_J1_B_RAW']:
 ls=sorted(labs(name),key=lambda x:xy(x)[0]);source=xy(ls[0]);targets=[xy(x) for x in ls[1:]];spine=160.02
 wire(source,(spine,source[1]))
 for dest in targets:wire((spine,source[1]),(spine,dest[1]),dest)
 sc.dot((spine,source[1]))
 for n in ls[1:]:rms.remove(n)
# Each local DAC threshold is visibly routed to its own comparator.
for name,height in [('AVG_J1_LIMIT',30.48),('AVG_B_LIMIT',241.3)]:
 ls=sorted(labs(name),key=lambda x:xy(x)[0]);left,right=xy(ls[0]),xy(ls[-1]);bend=left[0]-5.08
 wire(right,(701.04,right[1]),(701.04,height),(bend,height),(bend,left[1]),left)
 for n in ls:rms.remove(n)
 sc.label(name,((bend+701.04)/2,height))
# A single RF input backbone supplies both J1 detectors; it is not a second termination.
ls=labs('RF_J1')
original_wires=[k.kids(k.get(w,'pts'),'xy') for w in k.kids(rms,'wire')]
def attached(pt):
 for pair in original_wires:
  a,b=[tuple(map(float,q[1:3])) for q in pair]
  if a[0]==b[0]==pt[0] and min(a[1],b[1])<=pt[1]<=max(a[1],b[1]):return True
  if a[1]==b[1]==pt[1] and min(a[0],b[0])<=pt[0]<=max(a[0],b[0]):return True
 return False
# The B input has two already-connected RF-labelled stubs; retain the lower one.
for w in list(k.kids(rms,'wire')):
 pair={tuple(map(float,q[1:3])) for q in k.kids(k.get(w,'pts'),'xy')}
 if pair in [{(46.99,270.51),(49.53,270.51)},{(49.53,270.51),(49.53,274.32)}]:rms.remove(w)
pts=[xy(n) for n in ls if attached(xy(n)) and xy(n)!=(46.99,270.51)]
for p in pts:wire(p,(22.86,p[1]))
wire((22.86,min(p[1] for p in pts)),(22.86,max(p[1] for p in pts)))
for n in ls:rms.remove(n)
sc.label('RF_J1',(22.86,min(p[1] for p in pts)))
# Bring the combining logic next to the gates it drives, and the acknowledge
# chain immediately below the RF activity logic instead of at the page edge.
g1=take(ctrl,(600,390,665,450));g2=take(ctrl,(720,390,790,450))
move(g1,ctrl,-344.17,-213.36,paths[names[2]])
move(g2,ctrl,-464.82,-100.33,paths[names[2]])
ack=take(ctrl,(25,500,450,580));move(ack,ctrl,0,-160.02,paths[names[2]])
cs=k.Sch(ctrl,paths[names[2]],names[2])
def link(net,route):
 labels=[n for n in k.kids(ctrl,'global_label') if n[1]==net]
 assert len(labels)==2,(net,len(labels))
 ends=sorted([xy(n) for n in labels]);points=route(*ends)
 for a,b in zip(points,points[1:]):
  assert a[0]==b[0] or a[1]==b[1],(net,a,b)
  cs.wire(a,b)
 # Keep one name for cross-sheet uses and probing, but show the local connection.
 ctrl.remove(labels[1])
link('HW_AVG_OK',lambda a,b:[a,b])
link('HW_AVG_RANGE_TRIP',lambda a,b:[a,(307.34,a[1]),(307.34,b[1]),b])
link('HW_RF_ACTIVITY',lambda a,b:[a,(177.8,a[1]),(177.8,b[1]),b])
link('HW_ACK_N',lambda a,b:[a,b])
link('HW_BASE_OK',lambda a,b:[a,(417.83,a[1]),(417.83,b[1]),b])
link('HW_CLEAR_N',lambda a,b:[a,(501.65,a[1]),(501.65,b[1]),b])
# Readable, repeated lane structure is also the proposed analog PCB zoning.
sc.text('ZONE ANALOGIQUE - IMPLANTATION CIBLE : ENTREES A GAUCHE, MESURE VERS LA DROITE',15.24,15.24,1.5)
for y,title in [(25.4,'J1 A - CHAINE PRINCIPALE'),(236.22,'J1 B - CHAINE REDONDANTE'),(445.77,'J2 - MESURE REFLECHIE VERS ADC')]:sc.text(title,30.48,y,1.27)
sc.text('Calibration locale : corrections de zero sous le multiplieur ; decouplages contre leur circuit.',300,200.66,1)
sc.text('Deux DAC distincts, commande SPI commune ; seuil commun choisi conservateur pour les DEUX calibrations.',300,411.48,1)
sc.text('J1 A/B : prelevement commun ; aucune garantie contre une panne de ce point commun.',300,429.26,1)
sc.text('ZONE ENTREE RF',30.48,566.42,1.27);sc.text('ZONE CARRE / FILTRE / CALIBRATION',200.66,566.42,1.27);sc.text('ZONE COMPARAISON / SEUILS',525.78,566.42,1.27)
cs=k.Sch(ctrl,paths[names[2]],names[2]);cs.text('VALIDATION ET MEMORISATION : CONDITIONS A GAUCHE, ARMEMENT ET COUPURE A DROITE',15.24,106.68,1.27)
cs.text('PRESENCE RF ET DEFAUTS',15.24,245.11,1.27)
cs.text('ACQUITTEMENT PHYSIQUE ET REARMEMENT AU REPOS',15.24,337.82,1.27)
cs.text('Les deux autorisations de moyenne arrivent de la zone analogique ; une seule limite depassee suffit.',520.7,467.36,1)
for sh in k.kids(main,'sheet'):
 if k.prop(sh,'Sheetfile')[2]==names[1]:k.prop(sh,'Sheetname')[2]=k.Q('ANALOGIQUE / J1 A+B / J2')
 if k.prop(sh,'Sheetfile')[2]==names[2]:k.prop(sh,'Sheetname')[2]=k.Q('LOGIQUE SECURITE / COUPURE')

# Align the fast RF front ends directly over the corresponding J1/J2 windows.
fast=f['detection_rapide.kicad_sch'];fp=paths['detection_rapide.kicad_sch']
j2front=take(fast,(195,20,335,95));reference=take(fast,(395,20,560,95))
move(j2front,fast,203.2,0,fp);move(reference,fast,-165.1,0,fp)
fs=k.Sch(fast,fp,'detection_rapide.kicad_sch')
def connect(root,sch,net,points):
 labels=[n for n in k.kids(root,'global_label') if n[1]==net]
 for a,b in zip(points,points[1:]):
  assert a[0]==b[0] or a[1]==b[1],(net,a,b)
  sch.wire(a,b)
 for n in labels[1:]:root.remove(n)
# Fan-outs are explicit; threshold wiring remains close to each comparator.
for net,spines,height in [('RF_CMP',[80.01,267.97],101.6),('RF2_CMP',[455.93],101.6)]:
 labels=[n for n in k.kids(fast,'global_label') if n[1]==net]
 pts=[xy(n) for n in labels];source=min(pts,key=lambda p:p[1]);targets=[p for p in pts if p[1]>110]
 fs.wire(source,(source[0],height))
 for spine in spines:
  fs.wire((source[0],height),(spine,height))
  near=[p for p in targets if abs(p[0]-spine)<10]
  fs.wire((spine,height),(spine,max(p[1] for p in near)))
  for p in near:fs.wire((spine,p[1]),p);fs.dot((spine,p[1]))
 for pt in pts:
  if pt!=source and pt[1]<110:
   fs.wire(source,(pt[0],source[1]));fs.wire((pt[0],source[1]),pt)
 for n in labels:
  if xy(n)!=source:fast.remove(n)
for net in ['V_OV_HI','V_OV_LO','V_DET_HI','V_DET_LO','V_OV2_HI','V_OV2_LO']:
 labels=sorted([n for n in k.kids(fast,'global_label') if n[1]==net],key=lambda n:xy(n)[0])
 a,b=xy(labels[0]),xy(labels[1]);elbow=b[0]-2.54
 fs.wire(a,(elbow,a[1]));fs.wire((elbow,a[1]),(elbow,b[1]));fs.wire((elbow,b[1]),b)
 fast.remove(labels[1])
# Keep each probing point beside the signal being probed, rather than in a
# remote test-point collection on the control page.
for ref,target,tx,ty in [('TP7',ctrl,744.22,137.16),('TP9',ctrl,744.22,73.66),('TP10',ctrl,462.28,406.4),('TP11',rms,132.08,104.14),('TP12',rms,132.08,524.51),('TP13',fast,50.8,30.48),('TP14',fast,350.52,81.28),('TP15',fast,269.24,290.83)]:
 sym=next(n for n in k.kids(ctrl,'symbol') if k.prop(n,'Reference')[2]==ref);x,y=xy(sym)
 group=take(ctrl,(x-3.81,y-5.08,x+20.32,y+15.24))
 destpath=paths[names[2]] if target is ctrl else (paths[names[1]] if target is rms else fp)
 move(group,target,tx-x,ty-y,destpath)
for n in k.kids(ctrl,'text'):
 if 'BOUCLE LOCALE' in str(n[1]):ctrl.remove(n)
for n in k.kids(fast,'text'):
 if str(n[1])=='J2 REFLECHI':k.get(n,'at')[1]=k.num(398.78)
 if str(n[1])=='REFERENCE FIXE ET BIAS RF':k.get(n,'at')[1]=k.num(228.6)
# Eight ADC input chains are now eight ordered rows, visibly fanning into the ADC.
adc=f['monitoring_adc.kicad_sch'];ap=paths['monitoring_adc.kicad_sch']
groups=[take(adc,b) for b in [(15,20,130,65),(15,65,130,110),(15,110,130,155),(15,155,130,205),(150,30,225,65),(150,70,225,110),(150,110,225,150),(150,150,225,190)]]
right=take(adc,(235,15,405,260));move(right,adc,76.2,101.6,ap)
for group,dx,dy in zip(groups,[0,0,0,0,-88.9,-88.9,-88.9,-88.9],[0,0,162.56,152.4,81.28,81.28,81.28,81.28]):move(group,adc,dx,dy,ap)
k.get(adc,'paper')[1]=k.Q('A2');adc[:]=[n for n in adc if not k.tag(n,'text')]
# Pull the acquisition RC components toward the ADC, while leaving the buffers
# on the source side. Stretch boundary wires rather than adding labelled islands.
def shift_region_x(root,box,dx):
 for n in root:
  if not isinstance(n,list):continue
  if n[0] in ['symbol','global_label','label','junction','no_connect']:
   a=k.get(n,'at')
   if a is not None and inside(a,box):
    holder=[];move([n],holder,dx,0,ap)
  elif n[0]=='wire':
   for pt in k.kids(k.get(n,'pts'),'xy'):
    if inside(pt,box):pt[1]=k.num(float(pt[1])+dx)
for y in [48.26,88.9,129.54,170.18,210.82,251.46,292.1,332.74]:shift_region_x(adc,(80.01,y-6.35,130,y+20.32),129.54)
asch=k.Sch(adc,ap,'monitoring_adc.kicad_sch')
for ch,spine in enumerate([308.61,298.45,288.29,278.13,259.08,269.24,279.4,289.56]):
 net='ADC_CH'+str(ch);labels=sorted([n for n in k.kids(adc,'global_label') if n[1]==net],key=lambda n:xy(n)[0]);a,b=[xy(n) for n in labels]
 connect(adc,asch,net,[a,(spine,a[1]),(spine,b[1]),b])
asch.text('MONITORING - HUIT VOIES ALIGNEES VERS UN ADC UNIQUE',15.24,15.24,1.5)
for ch,y,title in [(0,48.26,'RMS J1'),(1,88.9,'RMS J2'),(2,129.54,'SEUIL J1 HAUT'),(3,170.18,'SEUIL J1 BAS'),(4,210.82,'SEUIL J2 HAUT'),(5,251.46,'SEUIL J2 BAS'),(6,292.1,'CONTROLE +5 V / 2'),(7,332.74,'CONTROLE +3.3 V / 2')]:asch.text('CH'+str(ch)+' - '+title,40.64 if ch==7 else 15.24,y-(27.94 if ch>=6 else 13.97),1)
asch.text('RETOURS LOGIQUES DE LA COMMANDE AMPLI',360.68,276.86,1.27)
asch.text('Les sorties RMS restent aussi disponibles vers le STM32. Placer les RC contre les entrees ADC.',15.24,378.46,1)
# Show the physical coax and shutdown connector connections locally.
itf=f['interface_tomco.kicad_sch'];isch=k.Sch(itf,paths['interface_tomco.kicad_sch'],'interface_tomco.kicad_sch')
for net,points in [
 ('TXgateIn',[(43.18,104.14),(43.18,83.82),(116.84,83.82),(116.84,72.39),(125.73,72.39)]),
 ('TXgateOut',[(214.63,53.34),(228.6,53.34),(228.6,72.39),(241.3,72.39)]),
 ('TOMCO_AUX5',[(91.44,160.02),(106.68,160.02),(106.68,196.85),(59.69,196.85),(59.69,213.36)]),
 ('StatusIn',[(200.66,160.02),(269.24,160.02),(269.24,231.14),(238.76,231.14)]),
 ('StatusOut',[(200.66,165.1),(264.16,165.1),(264.16,236.22),(238.76,236.22)])]:
 connect(itf,isch,net,points)
# Input/output pull-down junctions sit on the visible gate conductors.
isch.wire((116.84,72.39),(116.84,50.8));isch.wire((116.84,50.8),(148.59,50.8));isch.dot((116.84,72.39));isch.wire((228.6,72.39),(228.6,104.14));isch.wire((228.6,104.14),(241.3,104.14));isch.dot((228.6,72.39))

for n,r in f.items():(B/n).write_text(k.out(r)+'\n',encoding='utf8')
print('Analog measurement chains regrouped into complete parallel lanes; no component added or removed.')
