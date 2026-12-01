"""Refactor the guardian into existing sheets; deterministic input snapshot.

--restore rebuilds from this operation's snapshot, never the older generator.
Retains UUIDs of kept physical components. No firmware/PCB edits.
"""
from pathlib import Path
import ast,copy,json,shutil,sys
import kicad_edit as k

snap=Path('tmp/before_power_average_20261023')
if '--restore' not in sys.argv:
    assert not snap.exists(),'Use --restore for an explicit rebuild'
    snap.mkdir(parents=True)
    for p in k.BASE.iterdir():
        if p.suffix in ['.kicad_sch','.kicad_sym','.kicad_pro','.net']:shutil.copy2(p,snap/p.name)
    for src in ['tmp/simplified.xml','tmp/simplified_erc.json']:
        shutil.copy2(src,snap/Path(src).name)
assert snap.exists()
files={p.name:k.parse(p.read_text(encoding='utf8')) for p in snap.glob('*.kicad_sch')}
main=files['board_safety.kicad_sch'];rid=str(k.get(main,'uuid')[1]);paths={'board_safety.kicad_sch':'/'+rid}
for sh in k.kids(main,'sheet'):paths[str(k.prop(sh,'Sheetfile')[2])]='/'+rid+'/'+str(k.get(sh,'uuid')[1])
old={};libmap={}
for f,root in files.items():
    if f not in paths:continue
    for lib in k.kids(k.get(root,'lib_symbols'),'symbol'):libmap[str(lib[1])]=copy.deepcopy(lib)
    for s in k.kids(root,'symbol'):
        ref=str(k.prop(s,'Reference')[2]);un=int(k.get(s,'unit')[1])
        if not ref.startswith('#'):old[(ref,un)]=copy.deepcopy(s)
k.counts.update(R=127,C=126,U=58,TP=30)
powercount=70000
tree=ast.parse(Path('hardware/tools/merge_fast_detection.py').read_text(encoding='utf8'))
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ['field','power','wire','dot','label']],type_ignores=[]),'drawing','exec'))
sch=None;r=None;placed=set();removed=set()

def select(f,paper=None,rebuild=False):
    global sch,r
    r=files[f]
    if rebuild:
        r[:]=[n for n in r if not isinstance(n,list) or n[0] in ['version','generator','generator_version','uuid','paper','lib_symbols','title_block']]
        k.get(r,'lib_symbols')[:]=['lib_symbols',*[copy.deepcopy(v) for v in libmap.values()]]
    if paper:k.get(r,'paper')[1]=k.Q(paper)
    sch=k.Sch(r,paths[f],f)
def pp(s,p):return sch.pp(s,p)
def named(s,p,n,d='left',length=3.81):
    a=pp(s,p);dx,dy={'left':(-length,0),'right':(length,0),'up':(0,-length),'down':(0,length)}[d]
    b=(round(a[0]+dx,6),round(a[1]+dy,6));wire(a,b)
    if n in ['GND','+3.3V','+5V']:
        angle=({'left':270,'right':90,'down':0,'up':180} if n=='GND' else {'left':90,'right':270,'up':0,'down':180})[d]
        power(n,b,angle)
    else:label(n,b,180 if d=='left' else 0)
    return b
def fields(s,x,y):field(s,'Reference',x,y);field(s,'Value',x,y+2.54)
def put(ref,x,y,angle=0,unit=1,value=None):
    key=(ref,unit);assert key not in placed,key;placed.add(key)
    s=copy.deepcopy(old[key]);a=k.get(s,'at');dx=x-float(a[1]);dy=y-float(a[2]);a[:]=k.at(x,y,angle)
    for pr in k.kids(s,'property'):
        q=k.get(pr,'at')
        if q:q[1:3]=[k.num(float(q[1])+dx),k.num(float(q[2])+dy)]
    for prj in k.kids(k.get(s,'instances'),'project'):
        for path in k.kids(prj,'path'):path[1]=k.Q(sch.path)
    if value is not None:k.prop(s,'Value')[2]=k.Q(value)
    r.append(s);sch.syms[ref]=s;sch.syms[key]=s
    if ref.startswith(('R','C')):
        if angle%180==0:
            field(s,'Reference',x+2.54,y-1.27,'left');field(s,'Value',x+2.54,y+1.27,'left')
        else:fields(s,x,y-5.08)
    else:fields(s,x,y-17.78)
    return s
def passive(kind,value,x,y,h=False,ref=None,fp=None):
    if ref is None:
        k.counts[kind]+=1;ref=kind+str(k.counts[kind])
        fp=fp or ('Resistor_SMD:R_0603_1608Metric' if kind=='R' else 'Capacitor_SMD:C_0603_1608Metric')
        s=sch.add('Device:'+kind,ref,value,x,y,fp,angle=90 if h else 0)
    else:s=put(ref,x,y,90 if h else 0,value=value)
    if h:fields(s,x,y-5.08)
    else:
        field(s,'Reference',x+2.54,y-1.27,'left');field(s,'Value',x+2.54,y+1.27,'left')
    tol=next((p for p in k.kids(s,'property') if p[1]=='Tolerance'),None)
    if tol and kind=='R':tol[2]=k.Q('0.1%')
    elif kind=='R':s.append(['property',k.Q('Tolerance'),k.Q('0.1%'),k.at(x,y),['hide','yes'],['effects',['font',['size','1','1']]]])
    if kind=='R':s.append(['property',k.Q('TCR_requirement'),k.Q('<=25 ppm/K; qualify selected part and total operating tolerance'),k.at(x,y),['hide','yes'],['effects',['font',['size','1','1']]]])
    return s
def bypass(s,pin,caps,rail='+3.3V',top=None,offset=12.7):
    p=pp(s,pin);top=top if top is not None else p[1]-5.08
    a=(p[0],top);wire(p,a);power(rail,a)
    for i,ref in enumerate(caps):
        c=passive('C',str(k.prop(old[(ref,1)],'Value')[2]),p[0]+offset,top+i*7.62,True,ref)
        wire(a,(p[0],top+i*7.62),pp(c,1));dot((p[0],top+i*7.62));named(c,2,'GND','right',2.54)
def link(s,p,z,q):
    a=pp(s,p);b=pp(z,q);wire(a,(b[0],a[1]),b)
def pull(ref,n,x,y,rail='GND',value='10k'):
    z=passive('R',value,x,y,ref=ref);named(z,1,n,'up');named(z,2,rail,'down',2.54);return z
def divider(x,y,rt,rb,name,rail='HW_REF2V5',refs=(None,None),cap=None):
    a=passive('R',rt,x,y-7.62,ref=refs[0]);b=passive('R',rb,x,y+7.62,ref=refs[1]);m=(x,y)
    wire(pp(a,2),m,pp(b,1));dot(m);named(a,1,rail,'up',2.54);named(b,2,'GND','down',2.54);label(name,m)
    if cap:
        c=passive('C','1nF',x+12.7,y+7.62,ref=cap);wire(m,(x+12.7,y),pp(c,1));named(c,2,'GND','down',2.54)
    return m
def observe(name,out,x,y,ref=None,value='47k'):
    z=passive('R',value,x,y,True,ref);named(z,1,name);named(z,2,out,'right');return z
def tp(ref,n,x,y):
    s=put(ref,x,y);field(s,'Reference',x+2.54,y-3.81,'left');field(s,'Value',x+2.54,y-1.27,'left',True);named(s,1,n,'down',2.54);return s
def note(t,x,y,size=1.27):sch.text(t,x,y,size)

# Interlock: four supervisors, one watchdog, one OR package, one HC11, one HC14.
select('interverrouillage.kicad_sch','A1',True)
note('SUPERVISION ET COUPURE - CHAINE COMMUNE / ACQUITTEMENT PHYSIQUE',15.24,15.24,1.8)
def supervisor(ref,x,y,rail,rt,rb,rrefs,csense,ct,dec,out,pullref=None,manual=False):
    s=put(ref,x,y);fields(s,x+5.08,y-25.4);bypass(s,6,[dec]);named(s,2,'GND','down')
    a=pp(s,5);m=divider(x-43.18,a[1],rt,rb,ref+'_SENSE',rail,rrefs,csense);wire(a,m)
    c=passive('C',str(k.prop(old[(ct,1)],'Value')[2]),x-20.32,y+20.32,ref=ct);link(s,4,c,1);named(c,2,'GND','down',2.54)
    named(s,1,out,'right')
    if pullref:
        z=passive('R','10k',x+30.48,y+15.24,ref=pullref);a=pp(s,1);wire(a,(x+30.48,a[1]),pp(z,2));named(z,1,'+3.3V','up',2.54)
    if manual:
        named(s,3,'STOP_N');pull('R25','STOP_N',x-43.18,y+27.94,'+3.3V')
        sw=put('SW1',x-66.04,y+30.48);named(sw,1,'STOP_N');named(sw,2,'GND','right')
    else:named(s,3,'+3.3V')
supervisor('U18',85.09,58.42,'+5V','109k','10k',('R19','R20'),'C51','C52','C53','PWR5_OK','R21',True)
# DAC reference no longer sets any absolute limit. Its duplicate supervisor
# becomes unnecessary: bound networks use the separately supervised HW_REF2V5.
supervisor('U44',364.49,58.42,'+3.3V','68.1k','10k',('R83','R84'),'C103','C105','C104','HW_SUPPLY_OK','R87')
supervisor('U45',504.19,58.42,'HW_REF2V5','49.9k','10k',('R85','R86'),'C106','C108','C107','HW_SUPPLY_OK')
u=put('U43',83.82,148.59);fields(u,83.82,120.65);bypass(u,1,['C102']);named(u,10,'+3.3V','up',7.62)
for p in [5,11]:named(u,p,'GND','down')
for p in [3,6]:named(u,p,'+3.3V')
named(u,7,'WD');named(u,8,'WD_OK','right');sch.nc(u,9)
for pin,ref,x,y in [(2,'R80',33.02,171.45),(4,'R81',52.07,184.15)]:
    z=passive('R','10k',x,y,ref=ref);link(u,pin,z,1);named(z,2,'+3.3V','down')
z=passive('R','10k',114.3,163.83,ref='R82');a=pp(u,8);wire(a,(114.3,a[1]),pp(z,1));named(z,2,'+3.3V','down')
observe('WD_OK','WD_OK_MON',80.01,205.74,ref='R122')
note('UN SEUL WATCHDOG : fenetre cible WDI descendant 4 ms',15.24,229.87)

def single(ref,x,y,ins,out,dec):
    s=put(ref,x,y);fields(s,x,y-22.86)
    typ=str(k.prop(s,'Value')[2]);supply=5;bypass(s,supply,[dec]);named(s,2 if '1G11' in typ else 3,'GND','down',2.54)
    ps=[1,3,6] if '1G11' in typ else [2] if '1G04' in typ else [1,2]
    for p,n in zip(ps,ins):named(s,p,n)
    named(s,4,out,'right')
    if '1G04' in typ:sch.nc(s,1)
    return s
single('U22',184.15,137.16,['PWR5_OK','HW_SUPPLY_OK','WD_OK'],'HEALTH_OK','C59')
single('U23',184.15,207.01,['CONFIG_VALID','DAC_ALL_CS_N','DAC_LDAC_N'],'CONFIG_OK','C60')
pull('R27','CONFIG_VALID',133.35,217.17)
single('U21',275.59,137.16,['HW_OV_TRIP'],'OV_OK','C58')

gateinfo={
 'U47':('32',4,'C110'), 'U53':('14',6,'C118'), 'U54':('11',3,'C119')}
gateused={};supplied=set()
def multi(ref,unit,x,y,ins,out):
    typ,cap,dec=gateinfo[ref];s=put(ref,x,y,unit=unit);fields(s,x,y-12.7)
    mapping=({1:([1,2,13],12),2:([3,4,5],6),3:([9,10,11],8)} if typ=='11' else {1:([1],2),2:([3],4),3:([5],6),4:([9],8),5:([11],10),6:([13],12)} if typ=='14' else {1:([1,2],3),2:([4,5],6),3:([9,10],8),4:([12,13],11)})
    pins,op=mapping[unit]
    for pin,n in zip(pins,ins):named(s,pin,n)
    if out:named(s,op,out,'right')
    else:sch.nc(s,op)
    if ref not in supplied:
        supply=put(ref,x+10.16,y+25.4,unit=cap+1);field(supply,'Reference',x,y+25.4,hide=True);field(supply,'Value',x,y+27.94,hide=True)
        bypass(supply,14,[dec],offset=10.16);named(supply,7,'GND','down',2.54);supplied.add(ref)
    gateused.setdefault(ref,set()).add(unit)
    return s
multi('U54',1,377.19,137.16,['DAC_CS_N','DAC_AVG_CS_N','+3.3V'],'DAC_ALL_CS_N')
multi('U54',2,377.19,207.01,['HEALTH_OK','HW_AVG_OK','HW_CAL_OK'],'HW_BASE_OK')
multi('U54',3,473.71,137.16,['HW_BASE_OK','OV_OK','+3.3V'],'HW_CLEAR_N')
u=put('U58',473.71,207.01);fields(u,473.71,184.15);bypass(u,5,['C123'])
for p,n in [(1,'HW_ACK'),(2,'GND'),(3,'HW_MASTER_D'),(4,'HW_PERMIT'),(6,'HW_CLEAR_N')]:named(u,p,n,'down' if p==2 else 'right' if p==4 else 'left')

def timer(ref,x,y,inp,out,rset,cap,divrefs=None):
    s=put(ref,x,y);fields(s,x-12.7,y-24.13);bypass(s,5,[cap]);named(s,2,'GND','down',2.54);named(s,1,inp);named(s,6,out,'right')
    z=passive('R',str(k.prop(old[(rset,1)],'Value')[2]),x-20.32,y+17.78,ref=rset);link(s,3,z,1);named(z,2,'GND','down',2.54)
    if divrefs:
        top,bot=divrefs;m=divider(x-38.1,y-2.54,str(k.prop(old[(top,1)],'Value')[2]),str(k.prop(old[(bot,1)],'Value')[2]),out+'_DIV','+3.3V',divrefs);wire(pp(s,4),m)
    else:named(s,4,'GND')
    return s
note('PRESENCE RF POUR REARMEMENT AU REPOS - PAS DE LIMITE DE DUREE',15.24,251.46)
timer('U46',57.15,288.29,'RF_EVENTS','RF_PRESENT','R88','C109')
tp('TP8','RF_PRESENT',81.28,311.15)
multi('U47',1,128.27,274.32,['RF_PRESENT','HW_GATE_ACTUAL'],'HW_RF_ACTIVITY')
multi('U47',2,226.06,274.32,['Out','HW_RF_ACTIVITY'],'HW_BUSY')
multi('U47',3,328.93,274.32,['OV_TRIP','HW_AVG_RANGE_TRIP'],'HW_OV_TRIP')
multi('U47',4,429.26,274.32,['GND','GND'],None)
multi('U53',1,533.4,274.32,['GND'],None)
observe('RF_PRESENT','RF_PRESENT_MON',516.89,325.12,ref='R123')

note('J1 SEUL - MOYENNE ANALOGIQUE DE PUISSANCE ~10 s',15.24,353.06)
# Second RMS operation: Vout^2 follows the mean of the first VRMS squared.
# 100uF gives ~8.5s power-domain tau, not a rectangular 10s window.
zin=passive('R','100k',43.18,391.16,True);named(zin,1,'VRMS_J1_RAW')
z=passive('R','22.1k',63.5,411.48);wire(pp(zin,2),(63.5,391.16),pp(z,1));dot((63.5,391.16));named(z,2,'GND','down')
u=sch.add('Analog:LTC1966','U59','LTC1966IMS8',119.38,398.78,'Package_SO:MSOP-8_3x3mm_P0.65mm');fields(u,119.38,368.3)
for p in [1,3,4,6,8]:named(u,p,'GND','down' if p in [1,4,8] else 'left')
wire(pp(zin,2),(83.82,391.16),(83.82,pp(u,2)[1]),pp(u,2));label('AVG_J1_IN',(83.82,391.16));named(u,5,'AVG_J1_RMS','right');rmsout=pp(u,5)
p=pp(u,7);named(u,7,'+3.3V','up')
c=passive('C','100nF',p[0]+20.32,p[1],True);wire(p,pp(c,1));named(c,2,'GND','right')
c=passive('C','100uF FILM 10%',152.4,424.18,fp='Capacitor_THT:C_Rect_L41.5mm_W19.0mm_P37.50mm_MKS4');wire(rmsout,(152.4,rmsout[1]),pp(c,1));dot((152.4,rmsout[1]));named(c,2,'GND','down')
c.append(['property',k.Q('Qualification'),k.Q('WIMA MKS4C061007F series, 100uF 63V 10%, 41.5x19x32mm pitch37.5; qualify leakage/tau over temperature'),k.at(152.4,424.18),['hide','yes'],['effects',['font',['size','1','1']]]])
# Both halves of the old budget comparator are reused.
u=put('U51',226.06,398.78,unit=1);fields(u,226.06,378.46)
named(u,3,'AVG_J1_LIMIT');named(u,2,'AVG_J1_RMS');named(u,1,'HW_AVG_OK','right')
u=put('U51',330.2,398.78,unit=2);fields(u,330.2,378.46)
named(u,5,'AVG_J1_IN');named(u,6,'AVG_RANGE_LIMIT');named(u,7,'HW_AVG_RANGE_TRIP','right')
m=divider(287.02,439.42,'21.5k','10k','AVG_RANGE_LIMIT');a=pp(u,6);wire(m,(307.34,m[1]),(307.34,a[1]),a)
u=put('U51',365.76,434.34,unit=3);field(u,'Reference',355.6,434.34,hide=True);field(u,'Value',355.6,436.88,hide=True);bypass(u,8,['C114']);named(u,4,'GND','down')
# Dedicated bounded threshold DAC shares SPI; no MCU pin on averaging node.
u=sch.add('Analog_DAC:MCP4921-ESN','U60','MCP4921-ESN',459.74,398.78,'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm');fields(u,459.74,373.38)
for p,n in [(1,'+3.3V'),(2,'DAC_AVG_CS_N'),(3,'SPI2_SCK'),(4,'SPI2_MOSI'),(5,'GND'),(6,'HW_REF2V5'),(7,'GND'),(8,'DAC_AVG_RAW')]:named(u,p,n,'right' if p==8 else 'left')
p=pp(u,1);c=passive('C','100nF',p[0]+17.78,p[1]-10.16,True);wire(p,(p[0],p[1]-10.16),pp(c,1));named(c,2,'GND','right')
z=passive('R','10k',424.18,447.04);named(z,1,'+3.3V','up');named(z,2,'DAC_AVG_CS_N','down')
z=passive('R','100k',508,398.78,True);wire(pp(u,8),pp(z,1));daclimit=pp(z,2);wire(daclimit,(533.4,398.78));label('AVG_J1_LIMIT',(533.4,398.78));dot((533.4,398.78))
z=passive('R','1M',533.4,373.38);named(z,1,'HW_REF2V5','up');wire(pp(z,2),(533.4,398.78))
z=passive('R','3.9k',533.4,424.18);wire((533.4,398.78),pp(z,1));named(z,2,'GND','down')
note('CAVE film faible fuite ; tau puissance nominal ~8.5 s, a qualifier.',15.24,477.52)

note('BOUCLE LOCALE / BOUTON PHYSIQUE / REARMEMENT AU REPOS',15.24,492.76)
j=put('J17',59.69,520.7);named(j,1,'+3.3V');named(j,2,'HW_CAL_OK');pull('R104','HW_CAL_OK',74.93,538.48)
sw=put('SW2',124.46,520.7);named(sw,1,'+3.3V');a=pp(sw,2)
z=passive('R','10k',a[0],538.48,ref='R105');wire(a,pp(z,1));dot(a);named(z,2,'GND','down')
z=passive('R','22k',160.02,520.7,True,ref='R124');wire(a,pp(z,1));m=(180.34,520.7);wire(pp(z,2),m);label('HW_ACK_RC',m)
c=passive('C','1uF',180.34,538.48,ref='C126');wire(m,pp(c,1));named(c,2,'GND','down');dot(m)
multi('U53',3,218.44,520.7,['HW_ACK_RC'],'HW_ACK_N')
multi('U53',4,274.32,520.7,['HW_ACK_N'],'HW_ACK')
multi('U53',2,396.24,520.7,['HW_BUSY'],'HW_MASTER_D')
multi('U53',5,337.82,565.15,['GND'],None);multi('U53',6,396.24,565.15,['GND'],None)

# Operation latch and SSR driver are arranged in a separate narrow column.
note('AUTORISATION DU TIR ET SHUTDOWN',607.06,27.94)
single('U24',675.64,68.58,['HEALTH_OK','CONFIG_OK','HW_PERMIT'],'CLEAR_N','C61')
u=put('U25',675.64,142.24);fields(u,675.64,119.38);bypass(u,5,['C62'])
for p,n in [(1,'Reset'),(2,'GND'),(3,'+3.3V'),(4,'ARMED'),(6,'CLEAR_N')]:named(u,p,n,'down' if p==2 else 'right' if p==4 else 'left')
pull('R26','Reset',617.22,162.56);pull('R32','ARMED',718.82,162.56)
observe('ARMED','ARMED_MON',675.64,198.12,ref='R125')
single('U26',675.64,248.92,['ARMED','ANDOut'],'Blanking','C63')
observe('ANDOut','ANDOut_MON',637.54,290.83,ref='R126')
observe('Blanking','Blanking_MON',718.82,290.83,ref='R127')
u=put('Q1',703.58,370.84);fields(u,721.36,363.22)
z=passive('R','100',665.48,370.84,True,'R33');named(z,1,'ARMED');link(z,2,u,1)
m=pp(u,1);z=passive('R','10k',m[0]-10.16,393.7,ref='R34');wire(m,(m[0]-10.16,m[1]),pp(z,1));named(z,2,'GND','down')
named(u,2,'GND','down');named(u,3,'SSR_RETURN','right')
note('ARMED -> R33 -> grille Q1 : liaison explicite',607.06,429.26)
for ref,n,x,y in [('TP7','ARMED',617.22,459.74),('TP9','CLEAR_N',655.32,459.74),('TP10','GND',693.42,459.74),('TP11','Analog1',731.52,459.74),('TP12','Analog2',769.62,459.74),('TP13','RF_SENSE_BIASED',617.22,492.76),('TP14','VBIAS_RF',685.8,492.76),('TP15','OV_TRIP',754.38,492.76)]:tp(ref,n,x,y)
note('Durees gerees par STM32 ; moyenne non effacable par ARM, historique perdu hors tension.',15.24,579.12)


# Existing sheets are retained. Only add a CS stub and isolate MCU analog taps.
select('detection_rapide.kicad_sch')
j=sch.syms['J16'];a=pp(j,1)
for n in list(k.kids(r,'no_connect')):
    at=k.get(n,'at')
    if (float(at[1]),float(at[2]))==a:r.remove(n)
named(j,1,'DAC_AVG_CS_N')
select('board_safety.kicad_sch')
for n in k.kids(r,'global_label')+k.kids(r,'label'):
    if str(n[1]) in ['Analog1','Analog2']:n[1]=k.Q(str(n[1])+'_MCU')
select('mesures_rms.kicad_sch')
named(sch.syms['J10'],1,'VRMS_J1_RAW','left',5.08)
select('monitoring_adc.kicad_sch')
for unit,pin,raw,mon,y in [(1,1,'RMS_J1_BUFFER','Analog1_MCU',30.48),(2,7,'RMS_J2_BUFFER','Analog2_MCU',71.12)]:
    u=next(s for s in k.kids(r,'symbol') if k.prop(s,'Reference')[2]=='U29' and k.get(s,'unit')[1]==str(unit))
    z=passive('R','1k',96.52,y,True);a=pp(u,pin);wire(a,(78.74,a[1]),(78.74,y),pp(z,1));label(raw,(78.74,y));named(z,2,mon,'right')

for f in paths:
    usedlibs={str(k.get(s,'lib_id')[1]) for s in k.kids(files[f],'symbol')}
    usedlibs.update(str(k.get(s,'lib_name')[1]) for s in k.kids(files[f],'symbol') if k.get(s,'lib_name'))
    libs=k.get(files[f],'lib_symbols');libs[:]=['lib_symbols',*[s for s in k.kids(libs,'symbol') if str(s[1]) in usedlibs]]
    (k.BASE/f).write_text(k.out(files[f])+'\n',encoding='utf8')
active_refs={str(k.prop(s,'Reference')[2]) for f in paths for s in k.kids(files[f],'symbol') if not str(k.prop(s,'Reference')[2]).startswith('#')}
oldrefs={ref for ref,u in old}
report={'before':len(oldrefs),'after':len(active_refs),'removed':sorted(oldrefs-active_refs),'added':sorted(active_refs-oldrefs)}
Path('tmp/power_average_manifest.json').write_text(json.dumps(report,indent=2),encoding='utf8')
print(report)
