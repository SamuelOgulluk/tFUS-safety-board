"""Apply the authorised schematic corrections to the saved 26 October sources.

No PCB/firmware access. Re-running deliberately uses this operation's backup.
"""
from pathlib import Path
import copy, ast, json
import kicad_edit as k

snap=Path('tmp/before_corrections_20261026/board_safety')
assert snap.is_dir()
names=['board_safety.kicad_sch','mesures_rms.kicad_sch','detection_rapide.kicad_sch',
       'interverrouillage.kicad_sch','interface_tomco.kicad_sch','monitoring_adc.kicad_sch']
files={n:k.parse((snap/n).read_text(encoding='utf8')) for n in names}
main=files[names[0]];rid=str(k.get(main,'uuid')[1]);paths={names[0]:'/'+rid}
for sh in k.kids(main,'sheet'):paths[str(k.prop(sh,'Sheetfile')[2])]='/'+rid+'/'+str(k.get(sh,'uuid')[1])
old={}
for name,root in files.items():
 for s in k.kids(root,'symbol'):
  if not str(k.prop(s,'Reference')[2]).startswith('#'):old[(str(k.prop(s,'Reference')[2]),int(k.get(s,'unit')[1]))]=copy.deepcopy(s)
k.counts.update({prefix:max(int(ref[len(prefix):]) for ref,unit in old if ref.startswith(prefix) and ref[len(prefix):].isdigit()) for prefix in ['R','C','U','TP']})
tree=ast.parse(Path('hardware/tools/merge_fast_detection.py').read_text(encoding='utf8'))
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ['field','power','wire','dot','label']],type_ignores=[]),'drawing','exec'))
powercount=90000
libroot=k.parse((snap/'RF_Verified.kicad_sym').read_text(encoding='utf8'))

def custom(name,pins,fp,url,w=10.16,h=15.24):
 """Pins are (number, name, type, x, y, angle), using library coordinates."""
 s=['symbol',k.Q(name),['pin_names',['offset','0.508']],['in_bom','yes'],['on_board','yes']]
 for key,val in [('Reference','U'),('Value',name),('Footprint',fp),('Datasheet',url)]:
  s.append(['property',k.Q(key),k.Q(val),k.at(0,h+2.54),['effects',['font',['size','1.27','1.27']]]])
 s.append(['symbol',k.Q(name+'_0_1'),['rectangle',['start',k.num(-w),k.num(h)],['end',k.num(w),k.num(-h)],['stroke',['width','0.254'],['type','default']],['fill',['type','background']]]])
 body=['symbol',k.Q(name+'_1_1')]
 for num,n,typ,x,y,a in pins:
  body.append(['pin',typ,'line',k.at(x,y,a),['length','2.54'],['name',k.Q(n),['effects',['font',['size','1','1']]]],['number',k.Q(str(num)),['effects',['font',['size','1','1']]]]])
 s.append(body);libroot.append(s);s=copy.deepcopy(s);s[1]=k.Q('RF_Verified:'+name)
 return s

customlibs={}
customlibs['AD734BNZ']=custom('AD734BNZ',[
 (1,'X1','input',-12.7,10.16,0),(2,'X2','input',-12.7,7.62,0),
 (6,'Y1','input',-12.7,2.54,0),(7,'Y2','input',-12.7,0,0),
 (3,'U0','input',-12.7,-5.08,0),(4,'U1','input',-12.7,-7.62,0),(5,'U2','input',-12.7,-10.16,0),
 (14,'VP','power_in',0,17.78,270),(8,'VN','power_in',0,-17.78,90),
 (12,'W','output',12.7,5.08,180),(11,'Z1','input',12.7,0,180),
 (10,'Z2','input',12.7,-5.08,180),(9,'ER','output',12.7,-10.16,180),(13,'DD','input',12.7,-12.7,180)],
 'Package_DIP:DIP-14_W7.62mm','https://www.analog.com/media/en/technical-documentation/data-sheets/AD734.pdf')
customlibs['LTC3261EMSE']=custom('LTC3261EMSE',[
 (9,'VIN','power_in',-12.7,10.16,0),(10,'EN','input',-12.7,5.08,0),
 (11,'MODE','input',-12.7,0,0),(2,'RT','input',-12.7,-5.08,0),
 (8,'C+','passive',12.7,10.16,180),(5,'C-','passive',12.7,5.08,180),
 (4,'VOUT','power_out',12.7,-5.08,180),(13,'EP_GND','power_in',0,-17.78,90),
 *[(n,'NC','no_connect',12.7,-10.16-i*2.54,180) for i,n in enumerate([1,3,6,7,12])]],
 'Package_SO:MSOP-12-1EP_3x4.039mm_P0.65mm_EP1.651x2.845mm',
 'https://www.analog.com/media/en/technical-documentation/data-sheets/3261fb.pdf',h=22.86)
customlibs['TPS7A2601DRV']=custom('TPS7A2601DRV',[
 (6,'IN','power_in',-7.62,0,0),(4,'EN','input',-7.62,2.54,0),
 (1,'OUT','power_out',7.62,0,180),(2,'FB','input',7.62,-2.54,180),
 (3,'PG','open_collector',7.62,-5.08,180),(5,'GND','power_in',0,-7.62,90),(7,'EP','passive',0,-10.16,90)],
 'Package_SON:WSON-6-1EP_2x2mm_P0.65mm_EP1x1.6mm',
 'https://www.ti.com/lit/ds/symlink/tps7a26.pdf',w=5.08,h=5.08)
customlibs['TPS3700DDC']=custom('TPS3700DDC',[
 (3,'INA+','input',-12.7,5.08,0),(4,'INB-','input',-12.7,-2.54,0),
 (1,'OUTA','open_collector',12.7,5.08,180),(6,'OUTB','open_collector',12.7,-2.54,180),
 (5,'VDD','power_in',0,12.7,270),(2,'GND','power_in',0,-12.7,90)],
 'Package_TO_SOT_SMD:SOT-23-6','https://www.ti.com/lit/ds/symlink/tps3700.pdf',h=10.16)
customlibs['TPS3702AX33']=k.loadlib('Power_Supervisor:TPS3702')
s=customlibs['TPS3702AX33'];s[1]=k.Q('RF_Verified:TPS3702AX33')
for sub in k.kids(s,'symbol'):
 sub[1]=k.Q(str(sub[1]).replace('TPS3702_','TPS3702AX33_',1))
 for pin in k.kids(sub,'pin'):
  if str(k.get(pin,'number')[1]) in ['1','6']:pin[1]='open_collector'
k.prop(s,'Value')[2]=k.Q('TPS3702AX33');k.prop(s,'Datasheet')[2]=k.Q('https://www.ti.com/lit/ds/symlink/tps3702.pdf')
local=copy.deepcopy(s);local[1]=k.Q('TPS3702AX33');libroot.append(local)
# Same verified 8-pin dual-amplifier/comparator layout; retain the familiar template.
for new,source,url in [('TLV9032DR','Comparator:MCP6562','https://www.ti.com/lit/ds/symlink/tlv9032.pdf'),
                        ('OPA2192ID','Amplifier_Operational:MCP6002-xSN','https://www.ti.com/lit/ds/symlink/opa2192.pdf')]:
 s=k.loadlib(source);prev=str(s[1]);s[1]=k.Q('RF_Verified:'+new)
 for sub in k.kids(s,'symbol'):sub[1]=k.Q(str(sub[1]).replace(prev.split(':')[-1]+'_',new+'_',1))
 k.prop(s,'Value')[2]=k.Q(new);k.prop(s,'Datasheet')[2]=k.Q(url)
 k.prop(s,'Footprint')[2]=k.Q('Package_SO:SOIC-8_3.9x4.9mm_P1.27mm')
 customlibs[new]=s;local=copy.deepcopy(s);local[1]=k.Q(new);libroot.append(local)
 # Replace inherited device descriptions as well as the displayed name.
 for obj in [s,local]:
  desc=next((p for p in k.kids(obj,'property') if p[1]=='Description'),None)
  if desc:desc[2]=k.Q('Precision dual '+('comparator' if new=='TLV9032DR' else 'operational amplifier')+'; manufacturer pin mapping verified')

def select(name):
 global sch,r
 r=files[name];sch=k.Sch(r,paths[name],name)
 for lib in customlibs.values():
  if not any(s[1]==lib[1] for s in k.kids(sch.libs,'symbol')):sch.libs.append(copy.deepcopy(lib))

def put(ref,x,y,value=None,unit=1,angle=0,libid=None,fp=None):
 oldsym=old.get((ref,unit))
 if libid is None:libid=str(k.get(oldsym,'lib_id')[1])
 s=sch.add(libid,ref,value or str(k.prop(oldsym,'Value')[2]),x,y,fp or (str(k.prop(oldsym,'Footprint')[2]) if oldsym else None),unit=unit,angle=angle)
 if oldsym:k.get(s,'uuid')[1]=k.get(oldsym,'uuid')[1]
 if ref.startswith(('R','C')):
  if angle==90:field(s,'Reference',x,y-5.08);field(s,'Value',x,y-2.54)
  else:field(s,'Reference',x+2.54,y-1.27,'left');field(s,'Value',x+2.54,y+1.27,'left')
 else:field(s,'Reference',x,y-20.32);field(s,'Value',x,y-17.78)
 return s
def pp(s,p):return sch.pp(s,p)
def net(s,p,name,d='left',length=3.81):
 a=pp(s,p);dx,dy={'left':(-length,0),'right':(length,0),'up':(0,-length),'down':(0,length)}[d];b=(round(a[0]+dx,6),round(a[1]+dy,6));wire(a,b)
 if name in ['+5V','+3.3V','+12V','GND']:
  power(name,b,({'left':270,'right':90,'down':0,'up':180} if name=='GND' else {'left':90,'right':270,'down':180,'up':0})[d])
 else:label(name,b,180 if d=='left' else 0)
 return b
def prop(s,key,value):
 p=next((p for p in k.kids(s,'property') if p[1]==key),None)
 if p:p[2]=k.Q(value)
 else:s.append(['property',k.Q(key),k.Q(value),k.at(*map(float,k.get(s,'at')[1:3])),['hide','yes'],['effects',['font',['size','1','1']]]])
def passive(kind,value,x,y,ref=None,h=False,fp=None,tol=None):
 if not ref:k.counts[kind]+=1;ref=kind+str(k.counts[kind])
 s=put(ref,x,y,value,angle=90 if h else 0,libid='Device:'+kind,fp=fp or ('Resistor_SMD:R_0603_1608Metric' if kind=='R' else 'Capacitor_SMD:C_0603_1608Metric'))
 if kind=='R':prop(s,'Tolerance',tol or '0.1%');prop(s,'TCR_requirement','<=10 ppm/K; total operating tolerance <=0.2% must be qualified')
 if tol:prop(s,'Tolerance',tol)
 return s
def change(ref,value):
 for s in k.kids(r,'symbol'):
  if k.prop(s,'Reference')[2]==ref:k.prop(s,'Value')[2]=k.Q(value)
def replace_net(oldname,newname):
 for n in r:
  if isinstance(n,list) and n[0] in ['global_label','label','hierarchical_label'] and n[1]==oldname:n[1]=k.Q(newname)
def clearbox(x1,y1,x2,y2):
 def inside(p):return x1<=float(p[1])<=x2 and y1<=float(p[2])<=y2
 kept=[]
 for n in r:
  if not isinstance(n,list):kept.append(n);continue
  a=k.get(n,'at')
  remove=n[0] in ['symbol','text','global_label','label','junction','no_connect'] and a and inside(a)
  if n[0]=='wire':remove=all(inside(p) for p in k.kids(k.get(n,'pts'),'xy'))
  if not remove:kept.append(n)
 r[:]=kept
def dec(s,pin,x,y,rail,ref=None,value='100nF',fp=None):
 a=pp(s,pin);c=passive('C',value,x,y,ref=ref,h=True,fp=fp)
 wire(a,(a[0],y),pp(c,1));dot((a[0],y));net(s,pin,rail,'up' if rail in ['+12V','+5V','+3.3V'] else 'down');net(c,2,'GND','right',2.54)
 return c
def divider(x,y,top,bot,rail,out):
 a=passive('R',top,x,y-7.62);b=passive('R',bot,x,y+7.62)
 m=(x,y);wire(pp(a,2),m,pp(b,1));dot(m);net(a,1,rail,'up');net(b,2,'GND','down');label(out,m)
 return m
def tp(name,x,y):
 k.counts['TP']+=1;s=sch.add('Connector:TestPoint','TP'+str(k.counts['TP']),name,x,y,'TestPoint:TestPoint_Pad_D1.5mm');net(s,1,name,'down',2.54)
 field(s,'Reference',x+2.54,y-3.81,'left');field(s,'Value',x+2.54,y-1.27,'left')

select('monitoring_adc.kicad_sch');change('R40','100');change('R41','100')
select('mesures_rms.kicad_sch')
for ref in ['U8','U9']:
 s=sch.syms[ref];a=pp(s,4)
 for n in list(k.kids(r,'wire')):
  if any((float(p[1]),float(p[2]))==a for p in k.kids(k.get(n,'pts'),'xy')):r.remove(n)
 net(s,4,'RF_RMS_EN5V')
 # Remove the now-unused enable-only supply stub up to the shared VPOS rail.
 x=60.96 if ref=='U8' else 201.93
 for n in list(k.kids(r,'wire')):
  pts=k.kids(k.get(n,'pts'),'xy')
  if all(float(p[1])==x for p in pts) and {float(p[2]) for p in pts}=={50.8,71.12}:
   r.remove(n);wire((x,50.8),(x,60.96)) # FLT3 capacitor shares the upper supply stub.
u=put('U66',220.98,137.16,'SN74AHCT1G14DBVR',libid='74xGxx:74AHCT1G14',fp='Package_TO_SOT_SMD:SOT-23-5')
net(u,2,'PWR5_OK_N');net(u,4,'RF_RMS_EN5V','right');net(u,3,'GND','down');sch.nc(u,1)
dec(u,5,241.3,124.46,'+5V')
sch.text('ENBL : commande 5 V tamponnee, apres supervision et delai de demarrage.',15.24,185.42,1.1)

select('board_safety.kicad_sch')
clearbox(69,17,126,55)
u=put('U7',97.79,30.48,'TPS7A2601DRVR',libid='RF_Verified:TPS7A2601DRV',fp='Package_SON:WSON-6-1EP_2x2mm_P0.65mm_EP1x1.6mm')
field(u,'Reference',97.79,19.05);field(u,'Value',97.79,21.59)
net(u,6,'+12V');net(u,1,'+5V','right');wire(pp(u,4),(86.36,27.94),(86.36,30.48));dot((86.36,30.48));sch.nc(u,3)
c=passive('C','2.2uF >=25V',77.47,40.64,ref='C12',fp='Capacitor_SMD:C_0805_2012Metric',tol='10% X7R; Ceff >=1uF');wire(pp(c,1),(77.47,30.48),pp(u,6));net(c,2,'GND','down')
c=passive('C','4.7uF >=16V',116.84,40.64,ref='C13',fp='Capacitor_SMD:C_0805_2012Metric',tol='10% X7R; Ceff >=1uF');wire(pp(c,1),(116.84,30.48),pp(u,1));net(c,2,'GND','down')
wire(pp(u,5),pp(u,7));net(u,7,'GND','down')
divider(147.32,58.42,'30.3k','10k','+5V','REG5_FB');net(u,2,'REG5_FB','right')

select('interverrouillage.kicad_sch')
# Reuse one unused Schmitt inverter; the second, AHCT inverter drives the RF enables at 5 V.
clearbox(320,550,355,585)
u=put('U53',337.82,565.15,unit=5);net(u,11,'PWR5_OK');net(u,10,'PWR5_OK_N','right')
# Same pin coordinates as the original dual comparator.
for s in k.kids(r,'symbol'):
 if k.prop(s,'Reference')[2]=='U51':k.get(s,'lib_id')[1]=k.Q('RF_Verified:TLV9032DR');k.prop(s,'Value')[2]=k.Q('TLV9032DR')
replace_net('AVG_J1_RMS','AVG_J1_POWER');replace_net('AVG_J1_IN','NEG12_SENSE')
change('R19','100k') # U18 keeps reset delay; the new precision window sets 5 V validity.
change('R85','48.7k') # Normal reference minimum must remain above its worst release threshold.
change('R133','2.49k');change('R134','10k');change('R135','1k')
for ref in ['R130','R131','R133','R134','R135']:
 prop(sch.syms[ref],'TCR_requirement','<=10 ppm/K; total operating tolerance <=0.2% must be qualified')
clearbox(15,360,200,474)
# Explicit squarer: default denominator 10 V, feedback W -> Z1.
u=put('U59',73.66,396.24,'AD734BNZ',libid='RF_Verified:AD734BNZ',fp='Package_DIP:DIP-14_W7.62mm')
field(u,'Reference',73.66,365.76);field(u,'Value',73.66,368.3)
for p in [1,6]:net(u,p,'VRMS_J1_RAW')
for p in [2,3,4,5,7]:net(u,p,'GND')
for p in [9,13]:sch.nc(u,p)
net(u,10,'GND','right');net(u,12,'AVG_J1_SQUARE','right')
a=pp(u,12);b=pp(u,11);wire(a,(a[0]+7.62,a[1]),(a[0]+7.62,b[1]),b);dot(a)
dec(u,14,99.06,375.92,'+12V',ref='C127');dec(u,8,99.06,420.37,'NEG12')
# Add the 0.25 V pedestal AFTER the RC: it must not create a false-low startup transient.
# A generates -2.5 V. B gives 1.1*RC + 0.25 V with 10k/100k feedback.
ua=put('U61',69.85,452.12,'OPA2192ID',libid='RF_Verified:OPA2192ID',fp='Package_SO:SOIC-8_3.9x4.9mm_P1.27mm')
field(ua,'Reference',69.85,434.34);field(ua,'Value',69.85,436.88)
net(ua,3,'GND');net(ua,1,'AVG_NEG_BIAS','right')
z=passive('R','100k',43.18,454.66,ref='R128',h=True);net(z,1,'HW_REF2V5');wire(pp(z,2),pp(ua,2))
z=passive('R','100k',69.85,467.36,ref='R129',h=True)
a=pp(ua,2);b=pp(ua,1);wire(a,(a[0]-2.54,a[1]),(a[0]-2.54,467.36),pp(z,1));wire(b,(b[0]+2.54,b[1]),(b[0]+2.54,467.36),pp(z,2))
ub=put('U61',167.64,396.24,'OPA2192ID',unit=2,libid='RF_Verified:OPA2192ID',fp='Package_SO:SOIC-8_3.9x4.9mm_P1.27mm')
z=passive('R','1M',124.46,393.7,h=True);net(z,1,'AVG_J1_SQUARE');wire(pp(z,2),pp(ub,5));dot(pp(z,2))
c=passive('C','10uF FILM 5%',139.7,414.02,ref='C128',fp='Capacitor_THT:C_Rect_L26.5mm_W8.5mm_P22.50mm_MKS4',tol='5% film; leakage must be qualified')
wire(pp(z,2),(139.7,393.7),pp(c,1));dot((139.7,393.7));net(c,2,'GND','down')
prop(c,'MPN','MKS4C051005F00JSSD')
prop(c,'Qualification','WIMA MKS4 10uF 63V 5%, 26.5x8.5x18.5mm pitch22.5; catalog March 2026. Qualify leakage and actual purchasing variant.')
a=pp(ub,7);b=pp(ub,6)
z=passive('R','10k',170.18,419.1,h=True)
wire(b,(154.94,b[1]),(154.94,419.1),pp(z,1));wire(a,(185.42,a[1]),(185.42,419.1),pp(z,2))
z=passive('R','100k',142.24,441.96,h=True);net(z,1,'AVG_NEG_BIAS');wire(pp(z,2),(154.94,441.96),(154.94,419.1));dot((154.94,419.1))
wire((185.42,419.1),(185.42,424.18));label('AVG_J1_POWER_BUFFER',(185.42,424.18),180)
us=put('U61',175.26,459.74,'OPA2192ID',unit=3,libid='RF_Verified:OPA2192ID',fp='Package_SO:SOIC-8_3.9x4.9mm_P1.27mm')
field(us,'Reference',175.26,439.42);field(us,'Value',175.26,441.96)
dec(us,8,195.58,447.04,'+12V');dec(us,4,195.58,472.44,'NEG12')
# Isolate comparator inputs from a potential +/-12 V amplifier fault.
z=passive('R','47k',200.66,408.94,h=True)
wire((185.42,408.94),pp(z,1));dot((185.42,408.94))
# The resistor, comparator and clamp form one visibly connected local group.
for n in list(k.kids(r,'global_label')):
 if n[1]=='AVG_J1_POWER':r.remove(n)
for n in list(k.kids(r,'wire')):
 pts=k.kids(k.get(n,'pts'),'xy')
 if {(float(p[1]),float(p[2])) for p in pts}=={(218.44,401.32),(214.63,401.32)}:r.remove(n)
wire(pp(z,2),(210.82,408.94),(210.82,401.32),pp(sch.syms[('U51',1)] if ('U51',1) in sch.syms else next(s for s in k.kids(r,'symbol') if k.prop(s,'Reference')[2]=='U51' and k.get(s,'unit')[1]=='1'),2))
d=put('D3',260.35,436.88,'BAV199,215',libid='Device:D_Dual_Series_AKC',fp='Package_TO_SOT_SMD:SOT-23')
net(d,1,'GND');net(d,2,'+3.3V','right')
dc=pp(d,3);wire((210.82,408.94),(210.82,dc[1]),dc);dot((210.82,408.94));label('AVG_J1_POWER',(240.03,dc[1]))
for name,y in [('AVG_J1_SQUARE',462.28),('AVG_J1_POWER_BUFFER',474.98)]:tp(name,226.06,y)
# Keep the existing .794 V reference; repurpose range comparator to supervise negative supply.
z=passive('R','10k',330.2,431.8);net(z,1,'HW_REF2V5','up');net(z,2,'NEG12_SENSE','down')
z=passive('R','60.4k',330.2,454.66);net(z,1,'NEG12_SENSE','up');net(z,2,'NEG12','down')
wire((330.2,435.61),(330.2,450.85))
for n in k.kids(r,'text'):
 if 'tau puissance nominal' in str(n[1]):n[1]=k.Q('Puissance J1 : W = VRMS_J1_RAW^2 / 10 V ; Vmon = 1.1 x RC(W) + 0.25 V ; tau = 10 s. Calibration obligatoire.')
sch.text('U51B : perte NEG12 -> HW_AVG_RANGE_TRIP -> blank memorise. Aucun calcul STM32.',275,471,1.1)

# Two independent selected outputs give a tighter, asymmetric 5 V validity window.
# Actual released AX33 variant, SET high: UV=3.234 V / OV=3.366 V.
for ref,x,rt,which,sense in [('U63',184.15,'493','UV','PWR5_UV_SENSE'),('U64',278.13,'536','OV','PWR5_OV_SENSE')]:
 u=put(ref,x,54.61,'TPS3702AX33DDCR',libid='RF_Verified:TPS3702AX33',fp='Package_TO_SOT_SMD:SOT-23-6')
 net(u,5,'+3.3V','up');net(u,2,'GND','down');net(u,4,'+3.3V')
 net(u,1 if which=='UV' else 6,'STOP_N','right');sch.nc(u,6 if which=='UV' else 1)
 net(u,3,sense);divider(x-25.4,80.01,rt,'1k','+5V',sense)
 dec(u,5,x+20.32,34.29,'+3.3V')
sch.text('5 V : UV ~4.828 V ; OV ~5.170 V ; defaut -> MR U18 -> PWR5_OK bas.',140.97,106.68,1)
# Additional supply window for the precision multiplier; no firmware dependence.
u=put('U65',548.64,154.94,'TPS3700DDCR',libid='RF_Verified:TPS3700DDC',fp='Package_TO_SOT_SMD:SOT-23-6')
dec(u,5,574.04,137.16,'+3.3V');net(u,2,'GND','down');net(u,1,'STOP_N','right');net(u,6,'STOP_N','right')
net(u,3,'RAW12_UV');net(u,4,'RAW12_OV')
divider(518.16,187.96,'237k','10k','+12V','RAW12_UV')
divider(561.34,212.09,'352k','10k','+12V','RAW12_OV')
sch.text('+12 V : UV ~9.744 V / OV ~14.480 V ; NEG12 surveille par U51B.',487.68,243.84,1)

# Keep the negative supply with the other supplies on the existing root sheet.
select('board_safety.kicad_sch')
# Move two existing power flags clear of this local group, preserving their functions.
for s in k.kids(r,'symbol'):
 if str(k.get(s,'lib_id')[1])=='power:PWR_FLAG':
  a=k.get(s,'at');ox,oy=float(a[1]),float(a[2])
  if 120<ox<160 and 95<oy<120:
   # Keep its stub and attached power symbol in place; move the whole small group below.
   dx,dy=-69.85,40.64
   near=[]
   for n in r:
    if not isinstance(n,list):continue
    pos=k.get(n,'at')
    if pos and abs(float(pos[1])-ox)<.01 and abs(float(pos[2])-oy)<15:near.append(n)
    if n[0]=='wire' and all(abs(float(p[1])-ox)<.01 and abs(float(p[2])-oy)<15 for p in k.kids(k.get(n,'pts'),'xy')):near.append(n)
   for n in near:
    positions=[k.get(n,'at')] if k.get(n,'at') else k.kids(k.get(n,'pts'),'xy')
    if n[0]=='symbol':positions += [k.get(p,'at') for p in k.kids(n,'property')]
    for pos in positions:
     if pos:pos[1:3]=[k.num(float(pos[1])+dx),k.num(float(pos[2])+dy)]
for n in k.kids(r,'text'):
 if 'Un seul PCB' in str(n[1]):n[1]=k.Q('Signaux communs par labels.');k.get(n,'at')[1:3]=['15.24','148.59']
 if 'J5 : interface' in str(n[1]):n[1]=k.Q('J5 : STM32. J9 : commandes.');k.get(n,'at')[1:3]=['15.24','142.24']
u=put('U62',119.38,125.73,'LTC3261EMSE#PBF',libid='RF_Verified:LTC3261EMSE',fp='Package_SO:MSOP-12-1EP_3x4.039mm_P0.65mm_EP1.651x2.845mm')
field(u,'Reference',139.7,90.17);field(u,'Value',139.7,92.71)
for p in [9,10]:net(u,p,'+12V')
for p in [2,11,13]:net(u,p,'GND','down' if p==13 else 'left')
for p in [1,3,6,7,12]:sch.nc(u,p)
net(u,4,'NEG12','right')
c=passive('C','1uF >=25V',157.48,118.11,fp='Capacitor_SMD:C_0805_2012Metric',tol='10% X7R')
for p,cp in [(8,1),(5,2)]:a=pp(u,p);b=pp(c,cp);wire(a,(b[0],a[1]),b)
dec(u,9,142.24,100.33,'+12V',value='10uF >=25V',fp='Capacitor_SMD:C_1206_3216Metric')
c=passive('C','10uF >=25V',170.18,143.51,fp='Capacitor_SMD:C_1206_3216Metric',tol='10% X7R');net(c,1,'GND','up');net(c,2,'NEG12','down')

# Preserve the project library and sources; no PCB or firmware write.
(k.BASE/'RF_Verified.kicad_sym').write_text(k.out(libroot)+'\n',encoding='utf8')
for name,root in files.items():
 (k.BASE/name).write_text(k.out(root)+'\n',encoding='utf8')
print('Applied schematic-only corrections to six existing sheets.')

