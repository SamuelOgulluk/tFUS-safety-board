"""Add a fixed, conservative hardware guardian to the existing two sheets.

One-shot editor. --restore explicitly rebuilds from its own saved snapshot.
No MCU firmware or PCB routing is generated here.
"""
from pathlib import Path
import ast, copy, json, shutil, sys
import kicad_edit as k

snap=Path('tmp/before_autonomous_guards_20261023')
if '--restore' not in sys.argv:
    assert not snap.exists(), 'Use --restore to rebuild the saved version'
    snap.mkdir(parents=True)
    for p in k.BASE.glob('*'):
        if p.suffix in ['.kicad_sch','.kicad_pro','.kicad_sym','.net']:shutil.copy2(p,snap/p.name)
assert snap.exists()
main=k.parse((snap/'board_safety.kicad_sch').read_text(encoding='utf8'))
rid=str(k.get(main,'uuid')[1]); sheets={}
for sheet in k.kids(main,'sheet'):
    f=str(k.prop(sheet,'Sheetfile')[2])
    root=k.parse((snap/f).read_text(encoding='utf8'))
    sheets[f]=k.Sch(root,'/'+rid+'/'+str(k.get(sheet,'uuid')[1]),f)
k.counts.update(U=37,R=67,C=95,TP=30,SW=1,J=16)
powercount=40000
# Reuse only drawing definitions; never execute the old merge operation.
tree=ast.parse(Path('hardware/tools/merge_fast_detection.py').read_text(encoding='utf8'))
keep={'field','power','wire','dot','label'}
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in keep],type_ignores=[]),'drawing','exec'))

def select(f):
    global sch,r
    sch=sheets[f];r=sch.r;k.get(r,'paper')[1]=k.Q('A2')

def point(s,p):return sch.pp(s,p)
def named(s,p,n,d='left',length=3.81,local=False):
    a=point(s,p);dx,dy={'left':(-length,0),'right':(length,0),'up':(0,-length),'down':(0,length)}[d]
    b=(round(a[0]+dx,6),round(a[1]+dy,6));wire(a,b)
    if n in ['GND','+3.3V','+5V']:
        angle=({'left':270,'right':90,'down':0,'up':180} if n=='GND' else {'left':90,'right':270,'up':0,'down':180})[d]
        power(n,b,angle)
    elif local:
        r.append(['label',k.Q(n),k.at(*b,0),['effects',['font',['size','1','1']],['justify','left','bottom']],k.uid()])
    else:label(n,b,180 if d=='left' else 0)
    return b

def add(lib,val,x,y,ref=None,unit=1,fp=None,angle=0,role=''):
    if ref is None:
        kind='U';k.counts[kind]+=1;ref=kind+str(k.counts[kind])
    s=sch.add(lib,ref,val,x,y,fp,unit,angle,role)
    if ref.startswith(('R','C')):
        if angle%180==0:
            field(s,'Reference',x+2.54,y-1.27,'left');field(s,'Value',x+2.54,y+1.27,'left')
        else:
            field(s,'Reference',x,y-5.08);field(s,'Value',x,y-2.54)
    else:
        field(s,'Reference',x,y-10.16);field(s,'Value',x,y-7.62)
    return s

def passive(kind,val,x,y,h=False,fp=None,role=''):
    k.counts[kind]+=1
    if fp is None:fp=('Resistor_SMD:R_0603_1608Metric' if kind=='R' else 'Capacitor_SMD:C_0603_1608Metric')
    s=add('Device:'+kind,val,x,y,kind+str(k.counts[kind]),fp=fp,angle=90 if h else 0,role=role)
    s.append(['property',k.Q('Tolerance'),k.Q('0.1%' if kind=='R' else '10% X7R'),k.at(x,y),['hide','yes'],['effects',['font',['size','1','1']]]])
    return s

def bypass(s,pin,rail='+3.3V',offset=12.7):
    p=point(s,pin);top=(p[0],p[1]-5.08);wire(p,top);power(rail,top)
    c=passive('C','100nF',p[0]+offset,top[1],True,role='Decouplage local '+str(k.prop(s,'Reference')[2]))
    wire(top,point(c,1));dot(top);named(c,2,'GND','right',2.54)

def rc_res(s,pin,value,rail,x,y,h=False):
    z=passive('R',value,x,y,h);a=point(s,pin);b=point(z,1)
    wire(a,(b[0],a[1]),b);named(z,2,rail,'down' if not h else 'left',2.54)
    return z

def divider(x,y,top,bottom,name,rail='HW_REF2V5',cap=False):
    a=passive('R',top,x,y-7.62);b=passive('R',bottom,x,y+7.62)
    m=(x,y);wire(point(a,2),m,point(b,1));dot(m)
    named(a,1,rail,'up',2.54);named(b,2,'GND','down',2.54);label(name,m)
    if cap:
        c=passive('C','1nF',x+15.24,y+7.62);wire(m,(x+15.24,y),point(c,1));named(c,2,'GND','down',2.54)
    return m

def note(t,x,y,size=1.27):sch.text(t,x,y,size)

# HC symbols are generic gate drawings, explicitly named and ordered as HC.
custom={}
for typ in ['32','11','08']:
    old='74xx:74LS'+typ;new='RF_Verified:74HC'+typ
    lib=k.loadlib(old);lib[1]=k.Q(new)
    for sub in k.kids(lib,'symbol'):
        sub[1]=k.Q(str(sub[1]).replace('74LS'+typ,'74HC'+typ))
    lib[:]=[v for v in lib if not (k.tag(v,'symbol') and str(v[1]).endswith('_2'))]
    k.prop(lib,'Value')[2]=k.Q('74HC'+typ)
    k.prop(lib,'Datasheet')[2]=k.Q('https://www.ti.com/lit/ds/symlink/sn74hc'+typ+'.pdf')
    k.prop(lib,'Description')[2]=k.Q('HC CMOS logic gate, 2-6 V supply; TI SN74HC'+typ+' pin mapping')
    custom[new]=lib
od=k.loadlib('Power_Supervisor:TPS3808DBV');od[1]=k.Q('RF_Verified:TPS3808G01_OD')
for sub in k.kids(od,'symbol'):
    sub[1]=k.Q(str(sub[1]).replace('TPS3808DBV','TPS3808G01_OD'))
    for pin in k.kids(sub,'pin'):
        if k.get(pin,'number')[1]=='1':pin[1]='open_collector'
custom[str(od[1])]=od

# Keep project symbol library and cached symbols identical.
libfile=k.BASE/'RF_Verified.kicad_sym'
if not (snap/libfile.name).exists():shutil.copy2(libfile,snap/libfile.name)
libroot=k.parse((snap/libfile.name).read_text(encoding='utf8'))
for libid,lib in custom.items():
    sym=copy.deepcopy(lib);sym[1]=k.Q(libid.split(':')[1]);libroot.append(sym)
libfile.write_text(k.out(libroot)+'\n',encoding='utf8')

packages={};used={};package_supply_done=set()
def gate(typ,idx,x,y,ins,out,local_inputs=()):
    if typ not in packages:
        packages[typ]=[];used[typ]=0
    capacity={'32':4,'11':3,'08':4,'14':6}[typ]
    pkg=(idx-1)//capacity;unit=(idx-1)%capacity+1
    while len(packages[typ])<=pkg:
        k.counts['U']+=1;packages[typ].append('U'+str(k.counts['U']))
    ref=packages[typ][pkg];libid=('74xx:74HC14' if typ=='14' else 'RF_Verified:74HC'+typ)
    if libid in custom and not any(z[1]==libid for z in k.kids(sch.libs,'symbol')):sch.libs.append(copy.deepcopy(custom[libid]))
    s=add(libid,'SN74HC'+typ+'DR',x,y,ref,unit,'Package_SO:SOIC-14_3.9x8.7mm_P1.27mm')
    pinsets=({1:([1,2,13],12),2:([3,4,5],6),3:([9,10,11],8)} if typ=='11' else
             {1:([1],2),2:([3],4),3:([5],6),4:([9],8),5:([11],10),6:([13],12)} if typ=='14' else
             {1:([1,2],3),2:([4,5],6),3:([9,10],8),4:([12,13],11)})
    pins,op=pinsets[unit]
    for pin,name in zip(pins,ins):named(s,pin,name,local=name in local_inputs)
    if out is None:sch.nc(s,op)
    else:named(s,op,out,'right')
    # Supply unit is immediately below the first gate of its package.
    if ref not in package_supply_done:
        powerunit=capacity+1
        supply=add(libid,'SN74HC'+typ+'DR',x+10.16,y+25.4,ref,powerunit,'Package_SO:SOIC-14_3.9x8.7mm_P1.27mm')
        field(supply,'Reference',x+5.08,y+25.4,'right',True);field(supply,'Value',x+5.08,y+27.94,'right',True)
        bypass(supply,14,offset=10.16);named(supply,7,'GND','down',2.54)
        package_supply_done.add(ref)
    used[typ]=max(used[typ],idx)
    return s

select('detection_rapide.kicad_sch')
note('PLAFONDS FIXES AUTONOMES - PAS DE COMMANDE STM32',421.64,15.24,1.5)
ref=add('Reference_Voltage:REF3025','REF3025AIDBZR',466.09,45.72)
bypass(ref,1,'+5V');named(ref,3,'GND','down',2.54)
p=point(ref,2);m=(p[0]+7.62,p[1]);wire(p,m);label('HW_REF2V5',m)
c=passive('C','1uF',m[0],m[1]+10.16);wire(m,point(c,1));dot(m);named(c,2,'GND','down',2.54)
field(ref,'Reference',444.5,38.1,'right');field(ref,'Value',444.5,40.64,'right')

def fixedwindow(y,rf,prefix,top,bottom,oridx):
    note(prefix+' - FENETRE PHYSIQUE',421.64,y-43.18)
    hi=prefix+'_HI';lo=prefix+'_LO'
    hm=divider(429.26,y-17.78,top,bottom,hi)
    lm=divider(449.58,y+22.86,bottom,top,lo)
    s=add('RF_Verified:TLV3502AIDR', 'TLV3502AIDR',492.76,y,fp='Package_SO:SOIC-8_3.9x4.9mm_P1.27mm')
    field(s,'Reference',480.06,y-25.4);field(s,'Value',480.06,y-22.86)
    bypass(s,8);named(s,5,'GND','down',2.54)
    for pin,n in [(1,rf),(4,rf)]:named(s,pin,n)
    for pin,m in [(2,hm),(3,lm)]:
        a=point(s,pin);wire(m,(464.82,m[1]),(464.82,a[1]),a)
    named(s,7,prefix+'_POS','right');named(s,6,prefix+'_NEG','right')
    gate('32',oridx,546.1,y,[prefix+'_POS',prefix+'_NEG'],prefix+'_TRIP')
fixedwindow(129.54,'RF_CMP','HW_J1','3.01k','6.98k',1)
fixedwindow(231.14,'RF2_CMP','HW_J2','3.01k','6.98k',2)
fixedwindow(332.74,'RF_CMP','HW_DET','4.99k','5.23k',3)
note('Seuils de banc a etalonner ; boucle CAL ouverte avant qualification.',15.24,317.5)

select('interverrouillage.kicad_sch')
note('SURVEILLANCE AUTONOME - COUPURE ET ACQUITTEMENT PHYSIQUE',421.64,15.24,1.5)
# All hardware faults reach the existing async-clear and shutdown chain.
old=sheets['interverrouillage.kicad_sch'].syms['U22']
p=point(old,6)
labels=[z for z in k.kids(r,'global_label') if z[1]=='WD_OK' and abs(float(k.get(z,'at')[2])-p[1])<.01]
assert len(labels)==1,[(z[1],k.get(z,'at')) for z in labels]
labels[0][1]=k.Q('HW_RUN_OK')

wd=add('Power_Supervisor:TPS3430WDRC','TPS3430WDRCR',481.33,60.96)
field(wd,'Reference',481.33,33.02);field(wd,'Value',481.33,35.56)
bypass(wd,1);named(wd,10,'+3.3V','up',5.08)
for pin in [5,11]:named(wd,pin,'GND','down',2.54)
for pin in [3,6]:named(wd,pin,'+3.3V')
named(wd,7,'WD');named(wd,8,'HW_WD_OK','right');sch.nc(wd,9)
for pin,x,y in [(2,435.61,78.74),(4,453.39,91.44)]:
    z=rc_res(wd,pin,'10k','+3.3V',x,y)
z=passive('R','10k',514.35,76.2);a=point(wd,8);wire(a,(514.35,a[1]),point(z,1));dot((514.35,a[1]));named(z,2,'+3.3V','down',2.54)
note('SET0=SET1=1 ; CWD/CRST = 10k vers 3V3',421.64,109.22)
note('WDI : fronts descendants espaces de 4 ms (cible firmware futur)',421.64,114.3)

def supervisor(y,rail,top,bottom):
    note('SURVEILLANCE '+rail,421.64,y-30.48)
    divider(436.88,y,top,bottom,rail+'_SENSE',rail,True)
    libid='RF_Verified:TPS3808G01_OD'
    if not any(z[1]==libid for z in k.kids(sch.libs,'symbol')):sch.libs.append(copy.deepcopy(custom[libid]))
    s=add(libid,'TPS3808G01DBVR',492.76,y)
    field(s,'Reference',480.06,y-24.13);field(s,'Value',480.06,y-21.59)
    bypass(s,6);named(s,2,'GND','down',2.54);named(s,3,'+3.3V')
    named(s,5,rail+'_SENSE');named(s,1,'HW_SUPPLY_OK','right')
    c=passive('C','10nF',477.52,y+20.32);a=point(s,4);wire(a,(477.52,a[1]),point(c,1));named(c,2,'GND','down',2.54)
supervisor(170.18,'+3.3V','68.1k','10k')
supervisor(259.08,'HW_REF2V5','49.9k','10k')
z=passive('R','10k',549.91,266.7);named(z,1,'HW_SUPPLY_OK','up');named(z,2,'+3.3V','down')

# Timers: single RSET, strapped DIV, attached local bypass.
def timer(lib,val,x,y,inp,out,rset,divtop=None,divbottom=None):
    s=add(lib,val,x,y)
    field(s,'Reference',x-12.7,y-24.13);field(s,'Value',x-12.7,y-21.59)
    bypass(s,5);named(s,2,'GND','down',2.54);named(s,1,inp);named(s,6,out,'right')
    z=passive('R',rset,x-20.32,y+17.78);a=point(s,3);wire(a,(x-20.32,a[1]),point(z,1));named(z,2,'GND','down',2.54)
    if divtop is None:named(s,4,'GND')
    else:
        # The configuration divider sits beside its DIV pin, joined explicitly.
        m=divider(x-38.1,y-2.54,divtop,divbottom,out+'_DIV','+3.3V')
        a=point(s,4);wire(a,m)
    return s

note('RF REELLE OU GATE - PAS DE REMISE A ZERO PAR ARM',15.24,306.07,1.5)
timer('Timer:LTC6993xS6-2','LTC6993IS6-2#TRMPBF',60.96,345.44,'HW_DET_TRIP','HW_RF_PRESENT','499k')
# The shared OR packages span both sheets. KiCad multi-unit symbols must reside
# on the same sheet for a simple, explicit hierarchy: use a separate OR package
# here, leaving the spare detection unit terminated locally later.
det_packages=copy.deepcopy(packages);det_used=copy.deepcopy(used)
packages={};used={}
gate('32',1,116.84,330.2,['HW_RF_PRESENT','HW_GATE_ACTUAL'],'HW_RF_ACTIVITY')
timer('Timer:LTC6994xS6-1','LTC6994IS6-1#TRMPBF',204.47,345.44,'HW_RF_ACTIVITY','HW_PULSE_TRIP','58.3k','1M','280k')
timer('Timer:LTC6993xS6-2','LTC6993IS6-2#TRMPBF',300.99,345.44,'HW_RF_ACTIVITY','HW_TRAIN_HOLD','122k','1M','392k')
gate('32',2,354.33,330.2,['HW_RF_ACTIVITY','HW_TRAIN_HOLD'],'HW_TRAIN_ACTIVITY')
timer('Timer:LTC6994xS6-1','LTC6994IS6-1#TRMPBF',448.31,350.52,'HW_TRAIN_ACTIVITY','HW_TRAIN_TRIP','105k','1M','681k')

# New logic and budgets occupy the added lower area, keeping old circuitry fixed.
# A1 height is used for this existing page: no additional hierarchy/sheets.
k.get(r,'paper')[1]=k.Q('A1')
note('BUDGETS ON EXPONENTIELS - INDEPENDANTS DU STM32 / NON RESETTABLES PAR ARM',15.24,416.56,1.5)
budget=add('Comparator:MCP6562','MCP6562-E/SN',86.36,459.74,unit=1,fp='Package_SO:SOIC-8_3.9x4.9mm_P1.27mm')
budgetref=str(k.prop(budget,'Reference')[2])
budget2=add('Comparator:MCP6562','MCP6562-E/SN',248.92,459.74,budgetref,2,'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm')
sup=add('Comparator:MCP6562','MCP6562-E/SN',104.14,487.68,budgetref,3,'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm')
field(sup,'Reference',104.14,487.68,hide=True);field(sup,'Value',104.14,490.22,hide=True)
bypass(sup,8);named(sup,4,'GND','down')
for s,x,cap,top,bot,name in [(budget,48.26,'1uF','6.98k','3.01k','HW_SHORT'),(budget2,210.82,'4.7uF','73.2k','10k','HW_LONG')]:
    rr=passive('R','1M',x,454.66,True)
    named(rr,1,'HW_RF_ACTIVITY');m=(x+10.16,454.66);wire(point(rr,2),m)
    cc=passive('C',cap+' FILM 5%',m[0],477.52,fp='Capacitor_THT:C_Rect_L16.5mm_W10.7mm_P15.00mm_MKT')
    k.prop(cc,'Tolerance')[2]=k.Q('5% low leakage film; qualify actual selected part')
    wire(m,point(cc,1));dot(m);a=point(s,2 if s is budget else 6);wire(m,(m[0],a[1]),a)
    named(cc,2,'GND','down',2.54)
    divider(x-15.24,500.38,top,bot,name+'_LIMIT')
    named(s,3 if s is budget else 5,name+'_LIMIT');named(s,1 if s is budget else 7,name+'_OK','right')
gate('08',1,327.66,452.12,['HW_SHORT_OK','HW_LONG_OK'],'HW_BUDGET_OK')
gate('32',3,419.1,434.34,['HW_FIXED_HF_TRIP','OV_TRIP'],'HW_HF_TRIP')
gate('14',1,477.52,434.34,['HW_HF_TRIP'],'HW_HF_OK')
gate('32',4,419.1,495.3,['HW_PULSE_TRIP','HW_TRAIN_TRIP'],'HW_TIME_TRIP')
gate('14',2,477.52,495.3,['HW_TIME_TRIP'],'HW_TIME_OK')
gate('11',1,561.34,434.34,['HW_HF_OK','HW_TIME_OK','HW_BUDGET_OK'],'HW_LIMITS_OK')
gate('11',2,561.34,497.84,['PWR5_OK','REF_OK','WD_OK'],'HW_RAW_HEALTH',local_inputs=['PWR5_OK','REF_OK'])
gate('11',3,650.24,434.34,['HW_SUPPLY_OK','HW_WD_OK','HW_LIMITS_OK'],'HW_GUARDS_OK')
gate('11',4,650.24,497.84,['HW_RAW_HEALTH','HW_GUARDS_OK','HW_CAL_OK'],'HW_CLEAR_N')

note('ACQUITTEMENT PHYSIQUE / DEFAUT PRIORITAIRE',579.12,15.24,1.5)
# Physical calibration / NC external stop loop; no fitted bypass in design.
k.counts['J']+=1
j=add('Connector_Generic:Conn_01x02','CAL / NC INTERLOCK',607.06,58.42,'J'+str(k.counts['J']),fp='Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical')
named(j,1,'+3.3V');named(j,2,'HW_CAL_OK')
z=passive('R','10k',624.84,76.2);named(z,1,'HW_CAL_OK','up');named(z,2,'GND','down',2.54)
note('OUVERT PAR DEFAUT : qualification / boucle locale requise',579.12,104.14)
k.counts['SW']+=1
sw=add('Switch:SW_Push','ACK PHYSIQUE',607.06,147.32,'SW'+str(k.counts['SW']),fp='Button_Switch_THT:SW_PUSH_6mm')
named(sw,1,'+3.3V');named(sw,2,'HW_ACK_RAW','right')
z=passive('R','10k',632.46,165.1);a=point(sw,2);wire(a,(632.46,a[1]),point(z,1));dot((632.46,a[1]));named(z,2,'GND','down',2.54)
timer('Timer:LTC6994xS6-2','LTC6994IS6-2#TRMPBF',718.82,167.64,'HW_ACK_RAW','HW_ACK','244k','1M','392k')
gate('32',5,632.46,238.76,['Out','HW_RF_ACTIVITY'],'HW_BUSY')
gate('14',3,718.82,238.76,['HW_BUSY'],'HW_MASTER_D')
latch=add('74xGxx:74LVC1G175','74LVC1G175GW',680.72,317.5,fp='Package_TO_SOT_SMD:SOT-363_SC-70-6')
for pin,n in [(1,'HW_ACK'),(2,'GND'),(3,'HW_MASTER_D'),(4,'HW_PERMIT'),(6,'HW_CLEAR_N')]:named(latch,pin,n,'right' if pin==4 else 'down' if pin==2 else 'left')
bypass(latch,5)
gate('08',2,767.08,317.5,['WD_OK','HW_PERMIT'],'HW_RUN_OK')
note('ACK accepte seulement Out=0 et absence activite RF.',579.12,353.06)
note('Budgets RC : ARM ne les efface pas. Hors tension : historique perdu.',15.24,558.8)

# Terminate all unused gates close to their package, never leave CMOS inputs open.
def unused_all(x,y):
    for typ in list(packages):
        cap={'32':4,'11':3,'08':4,'14':6}[typ]
        total=len(packages[typ])*cap
        for idx in range(used[typ]+1,total+1):
            n=3 if typ=='11' else 1 if typ=='14' else 2
            gate(typ,idx,x,y,['GND']*n,None)
            x+=40.64
            if x>800:x=589.28;y+=33.02
unused_all(589.28,383.54)
inter_packages=packages;inter_used=used
select('detection_rapide.kicad_sch');packages=det_packages;used=det_used
gate('32',4,546.1,76.2,['HW_J1_TRIP','HW_J2_TRIP'],'HW_FIXED_HF_TRIP')
# Tap the 3V3 gate telemetry buffer BEFORE its MCU isolation resistor.
sch=sheets['monitoring_adc.kicad_sch'];r=sch.r
u31=next(s for s in k.kids(r,'symbol') if k.prop(s,'Reference')[2]=='U31' and k.get(s,'unit')[1]=='2')
p=point(u31,4);label('HW_GATE_ACTUAL',p)
for sheet in sheets.values():
    if sheet.file in ['detection_rapide.kicad_sch','interverrouillage.kicad_sch','monitoring_adc.kicad_sch']:sheet.save()
Path('tmp/autonomous_guard_manifest.json').write_text(json.dumps(k.manifest,indent=2,ensure_ascii=False),encoding='utf8')
print('Added',len({x['ref'] for x in k.manifest if not x['ref'].startswith('#')}),'physical parts. Existing sheets retained.')
