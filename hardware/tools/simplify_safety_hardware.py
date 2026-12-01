"""Refactor the guardian into existing sheets; deterministic input snapshot.

--restore rebuilds from this operation's snapshot, never the older generator.
Retains UUIDs of kept physical components. No firmware/PCB edits.
"""
from pathlib import Path
import ast,copy,json,shutil,sys
import kicad_edit as k

snap=Path('tmp/before_simplification_20261023')
if '--restore' not in sys.argv:
    assert not snap.exists(),'Use --restore for an explicit rebuild'
    snap.mkdir(parents=True)
    for p in k.BASE.iterdir():
        if p.suffix in ['.kicad_sch','.kicad_sym','.kicad_pro','.net']:shutil.copy2(p,snap/p.name)
    for src in ['tmp/autonomy_after.xml','tmp/autonomy_after_erc.json']:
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
k.counts.update(R=108,C=123,U=58,TP=30)
powercount=60000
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

# RF: two buffers, two bounded windows and one fixed presence window.
select('detection_rapide.kicad_sch','A2',True)
note('DETECTION RAPIDE RF - UN DAC / SEUILS BORNES / PRESENCE COMMUNE',15.24,15.24,1.8)
def buffer(x,ic,couple,series,bias,iso,caps,raw,sense,buf,cmp):
    y=53.34;s=put(ic,x,y);fields(s,x+12.7,y-12.7)
    c=passive('C','100nF',x-54.61,y-2.54,True,couple);rr=passive('R','2.2k',x-39.37,y-2.54,True,series)
    named(c,1,raw);wire(pp(c,2),pp(rr,1));m=(x-22.86,y-2.54);wire(pp(rr,2),m,pp(s,3));dot(m);label(sense,m,90)
    z=passive('R','2.2k',m[0],y+15.24,ref=bias);wire(m,pp(z,1));named(z,2,'VBIAS_RF','down')
    z=passive('R','47',x+25.4,y,True,iso);f=(x+12.7,y);wire(pp(s,6),f,pp(z,1));dot(f);named(z,2,cmp,'right')
    b=pp(s,2);wire(f,(f[0],y+15.24),(b[0]-2.54,y+15.24),(b[0]-2.54,b[1]),b);label(buf,f)
    bypass(s,7,caps,'+5V',y-25.4);named(s,4,'GND','down',2.54)
    for p in [1,5,8]:sch.nc(s,p)
note('J1 INCIDENT',15.24,27.94);note('J2 REFLECHI',195.58,27.94)
buffer(90.17,'U12','C40','R11','R12','R10',['C35','C32'],'RF_J1','RF_SENSE_BIASED','RF_BUF','RF_CMP')
buffer(270.51,'U32','C81','R60','R61','R62',['C83','C82'],'RF_J2','RF2_SENSE_BIASED','RF2_BUF','RF2_CMP')
tp('TP29','RF2_CMP',311.15,78.74)
note('REFERENCE FIXE ET BIAIS RF',385.0,27.94)
u=put('U38',416.56,53.34);fields(u,395,43.18);bypass(u,1,['C96'],'+5V');named(u,3,'GND','down',2.54)
p=pp(u,2);m=(p[0]+10.16,p[1]);wire(p,m);label('HW_REF2V5',m)
c=passive('C','1uF',m[0],m[1]+12.7,ref='C97');wire(m,pp(c,1));named(c,2,'GND','down',2.54)
divider(485.14,53.34,'10k','10k','VBIAS_RF',refs=('R13','R14'))
for ref,x in [('C42',505.46),('C41',523.24)]:
    c=passive('C',str(k.prop(old[(ref,1)],'Value')[2]),x,68.58,ref=ref);wire((485.14,53.34),(x,53.34),pp(c,1));dot((x,53.34));named(c,2,'GND','down',2.54)
tp('TP6','VBIAS_RF',541.02,53.34)

bound_manifest=[]
def bounded_node(x,y,source,name,series,high,cap,ic,pin,tpref):
    # Scale selected for bounded output with DAC -0.3..5.8 V, optional GPIO
    # -0.3..3.6 V through 100k, and a conservative aggregate leakage budget.
    dr=passive('R','10k',x-20.32,y,True,series);named(dr,1,source)
    m=(x,y);wire(pp(dr,2),m);label(name,m,90);dot(m)
    rr=passive('R','1.91k' if high else '2.37k',x,y-17.78);wire(pp(rr,2),m);named(rr,1,'HW_REF2V5','up',2.54)
    gr=passive('R','2k' if high else '1.33k',x,y+17.78);wire(m,pp(gr,1));named(gr,2,'GND','down',2.54)
    cc=passive('C','1nF',x+15.24,y+17.78,ref=cap);wire(m,(x+15.24,y),pp(cc,1));named(cc,2,'GND','down',2.54)
    a=pp(ic,pin);route_x=a[0]-20.32;wire(m,(route_x,y),(route_x,a[1]),a)
    tp(tpref,name,x+15.24,y)
    bound_manifest.append({'name':name,'dac':series,'ref':str(k.prop(rr,'Reference')[2]),'gnd':str(k.prop(gr,'Reference')[2]),'high':high})

def fastwindow(x,ref,orr,rf,prefix,caprefs,orcap):
    y=171.45;s=put(ref,x,y);fields(s,x+7.62,y-25.4);bypass(s,8,caprefs,top=y-17.78);named(s,5,'GND','down')
    named(s,1,rf);named(s,4,rf)
    o=put(orr,x+45.72,y);fields(o,x+45.72,y-25.4);bypass(o,5,[orcap],top=y-15.24);named(o,3,'GND','down',2.54)
    for op,ip,mx in [(7,1,x+25.4),(6,2,x+30.48)]:
        a=pp(s,op);b=pp(o,ip);wire(a,(mx,a[1]),(mx,b[1]),b)
    named(o,4,prefix,'right');return s,o
note('J1 - DEPASSEMENT',15.24,104.14);note('PRESENCE RF FIXE',203.2,104.14);note('J2 - DEPASSEMENT',391.16,104.14)
u13,o15=fastwindow(97.79,'U13','U15','RF_CMP','OV1_TRIP',['C36','C33'],'C38')
bounded_node(46.99,142.24,'DAC_J1_HI','V_OV_HI','R15',True,'C47',u13,2,'TP1')
bounded_node(62.23,207.01,'DAC_J1_LO','V_OV_LO','R16',False,'C48',u13,3,'TP2')
u14,o16=fastwindow(285.75,'U14','U16','RF_CMP','RF_EVENTS',['C37','C34'],'C39')
for x,y,rt,rb,name,refs,cap,pin,tpr in [(224.79,142.24,'4.99k','5.23k','V_DET_HI',('R76','R77'),'C49',2,'TP3'),(240.03,207.01,'5.23k','4.99k','V_DET_LO',('R78','R79'),'C50',3,'TP4')]:
    m=divider(x,y,rt,rb,name,refs=refs);c=passive('C','1nF',x+15.24,y+15.24,ref=cap);wire(m,(x+15.24,y),pp(c,1));named(c,2,'GND','down',2.54)
    a=pp(u14,pin);mx=x+30.48;wire(m,(mx,y),(mx,a[1]),a);tp(tpr,name,x+15.24,y)
observe('RF_EVENTS','RF_EVENTS_MON',336.55,207.01,value='10k')
u33,o34=fastwindow(473.71,'U33','U34','RF2_CMP','OV2_TRIP',['C85','C84'],'C86')
bounded_node(412.75,142.24,'DAC_J2_HI','V_OV2_HI','R17',True,'C91',u33,2,'TP27')
bounded_node(427.99,207.01,'DAC_J2_LO','V_OV2_LO','R18',False,'C92',u33,3,'TP28')
tp('TP30','OV2_TRIP',542.29,171.45)
observe('OV2_TRIP','OV2_TRIP_MON',524.51,207.01)

# One four-channel DAC, all channels now used for OV thresholds.
note('DAC80504 - QUATRE SEUILS J1/J2',15.24,260.35)
u=put('U17',85.09,318.77);fields(u,110.49,278.13)
bypass(u,7,['C45','C44'],'+5V',283.21,17.78)
p=pp(u,16);top=(p[0],290.83);wire(p,top);power('+3.3V',top)
c=passive('C','100nF',p[0]-15.24,top[1],True,'C43');wire(pp(c,2),top);named(c,1,'GND','left',2.54)
for pin,name in [(8,'+3.3V'),(9,'GND'),(10,'+3.3V'),(6,'GND'),(17,'GND')]:named(u,pin,name,'down' if pin in [6,17] else 'left')
for pin,n in [(2,'DAC_J1_HI'),(3,'DAC_J1_LO'),(4,'DAC_J2_HI'),(5,'DAC_J2_LO'),(15,'SPI2_MISO')]:named(u,pin,n,'right')
for pin,ref,name,rail,x,y in [(11,'R29','DAC_LDAC_N','+3.3V',40.64,325.12),(12,'R28','DAC_CS_N','+3.3V',25.4,351.79),(14,'R31','SPI2_MOSI','GND',45.72,364.49),(13,'R30','SPI2_SCK','GND',66.04,364.49)]:
    z=passive('R','10k',x,y,ref=ref);a=pp(u,pin);wire(a,(x,a[1]),pp(z,1));label(name,(x,a[1]),180);named(z,2,rail,'down',2.54)
p=pp(u,1);c=passive('C','1uF',130.81,359.41,ref='C46');wire(p,(130.81,p[1]),pp(c,1));label('VREF_2V5',(130.81,p[1]));named(c,2,'GND','down',2.54);tp('TP5','VREF_2V5',148.59,p[1])

note('DEFAUT COMMUN',187.96,260.35)
u=put('U35',229.87,290.83);fields(u,229.87,267.97);bypass(u,5,['C87']);named(u,3,'GND','down')
named(u,1,'OV1_TRIP');named(u,2,'OV2_TRIP');named(u,4,'OV_TRIP','right');observe('OV_TRIP','OV_TRIP_MON',227.33,325.12)
note('RELECTURES ISOLEES - GPIO NE PILOTENT PAS LES SEUILS',302.26,260.35)
readbacks=[]
for name,out,x,y,rr,cc in [('V_OV_HI','V_OV_HI_MON',336.55,289.56,None,None),('V_OV_LO','V_OV_LO_MON',336.55,332.74,None,None),('V_OV2_HI','V_OV2_HI_ADC',458.47,289.56,'R66','C93'),('V_OV2_LO','V_OV2_LO_ADC',458.47,332.74,'R67','C94')]:
    z=observe(name,out,x,y,rr,'100k');m=pp(z,2);c=passive('C','10nF',m[0]+10.16,y+15.24,ref=cc);wire(m,(pp(c,1)[0],y),pp(c,1));named(c,2,'GND','down',2.54);label(out,(pp(c,1)[0],y));readbacks.append({'threshold':name,'series':str(k.prop(z,'Reference')[2]),'monitor':out})
j=put('J16',557.53,318.77);fields(j,557.53,295.91)
for pin,name in [(2,'GND'),(3,'V_OV2_HI_ADC'),(4,'V_OV2_LO_ADC'),(5,'OV2_TRIP_MON'),(6,'GND')]:named(j,pin,name)
sch.nc(j,1)
note('Presence fixe ; les quatre sorties du DAC sont reservees aux depassements.',15.24,392.43)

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
observe('WD_OK','WD_OK_MON',80.01,205.74)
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
single('U23',184.15,207.01,['CONFIG_VALID','DAC_CS_N','DAC_LDAC_N'],'CONFIG_OK','C60')
pull('R27','CONFIG_VALID',133.35,217.17)
single('U21',275.59,137.16,['OV_TRIP'],'OV_OK','C58')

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
multi('U54',1,377.19,137.16,['HW_TIME_OK','HW_SHORT_OK','HW_LONG_OK'],'HW_LIMITS_OK')
multi('U54',2,377.19,207.01,['HEALTH_OK','HW_LIMITS_OK','HW_CAL_OK'],'HW_BASE_OK')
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
note('RF REELLE OU GATE -> DUREE IMPULSION / DUREE TRAIN',15.24,251.46)
timer('U46',57.15,288.29,'RF_EVENTS','RF_PRESENT','R88','C109')
tp('TP8','RF_PRESENT',81.28,311.15)
multi('U47',1,128.27,274.32,['RF_PRESENT','HW_GATE_ACTUAL'],'HW_RF_ACTIVITY')
timer('U48',234.95,288.29,'HW_RF_ACTIVITY','HW_PULSE_TRIP','R89','C111',('R90','R91'))
timer('U49',349.25,288.29,'HW_RF_ACTIVITY','HW_TRAIN_HOLD','R92','C112',('R93','R94'))
multi('U47',2,417.83,274.32,['HW_RF_ACTIVITY','HW_TRAIN_HOLD'],'HW_TRAIN_ACTIVITY')
timer('U50',533.4,288.29,'HW_TRAIN_ACTIVITY','HW_TRAIN_TRIP','R95','C113',('R96','R97'))
multi('U47',3,476.25,340.36,['HW_PULSE_TRIP','HW_TRAIN_TRIP'],'HW_TIME_TRIP')
multi('U53',1,543.56,340.36,['HW_TIME_TRIP'],'HW_TIME_OK')

# Budgets and manual controls stay on the existing interlock page.
note('DEUX BUDGETS DE TEMPS RF - CONSERVES ENTRE ARMEMENTS',15.24,365.76)
for unit,x,rr,cc,refpair,lim,out,rt,rb in [(1,100.33,'R98','C115',('R99','R100'),'HW_SHORT_LIMIT','HW_SHORT_OK','6.98k','3.01k'),(2,265.43,'R101','C116',('R102','R103'),'HW_LONG_LIMIT','HW_LONG_OK','73.2k','10k')]:
    y=403.86;s=put('U51',x,y,unit=unit);fields(s,x,y-22.86)
    z=passive('R','1M',x-45.72,y-2.54,True,rr);named(z,1,'HW_RF_ACTIVITY');m=(x-30.48,y-2.54);wire(pp(z,2),m)
    c=passive('C',str(k.prop(old[(cc,1)],'Value')[2]),m[0],y+17.78,ref=cc);wire(m,pp(c,1));dot(m)
    a=pp(s,2 if unit==1 else 6);wire(m,(m[0],a[1]),a);named(c,2,'GND','down',2.54)
    lm=divider(x-53.34,y+48.26,rt,rb,lim,refs=refpair);a=pp(s,3 if unit==1 else 5);wire(lm,(a[0]-5.08,lm[1]),(a[0]-5.08,a[1]),a)
    named(s,1 if unit==1 else 7,out,'right')
u=put('U51',120.65,441.96,unit=3);field(u,'Reference',115.57,441.96,hide=True);field(u,'Value',115.57,444.5,hide=True);bypass(u,8,['C114']);named(u,4,'GND','down')
observe('RF_PRESENT','RF_PRESENT_MON',353.06,452.12)

note('BOUCLE LOCALE / BOUTON PHYSIQUE / REARMEMENT AU REPOS',15.24,492.76)
j=put('J17',59.69,520.7);named(j,1,'+3.3V');named(j,2,'HW_CAL_OK');pull('R104','HW_CAL_OK',74.93,538.48)
sw=put('SW2',124.46,520.7);named(sw,1,'+3.3V');a=pp(sw,2)
z=passive('R','10k',a[0],538.48,ref='R105');wire(a,pp(z,1));dot(a);named(z,2,'GND','down')
z=passive('R','22k',160.02,520.7,True);wire(a,pp(z,1));m=(180.34,520.7);wire(pp(z,2),m);label('HW_ACK_RC',m)
c=passive('C','1uF',180.34,538.48);wire(m,pp(c,1));named(c,2,'GND','down');dot(m)
multi('U53',3,218.44,520.7,['HW_ACK_RC'],'HW_ACK_N')
multi('U53',4,274.32,520.7,['HW_ACK_N'],'HW_ACK')
multi('U47',4,337.82,520.7,['Out','HW_RF_ACTIVITY'],'HW_BUSY')
multi('U53',2,396.24,520.7,['HW_BUSY'],'HW_MASTER_D')
multi('U53',5,337.82,565.15,['GND'],None);multi('U53',6,396.24,565.15,['GND'],None)

# Operation latch and SSR driver are arranged in a separate narrow column.
note('AUTORISATION DU TIR ET SHUTDOWN',607.06,27.94)
single('U24',675.64,68.58,['HEALTH_OK','CONFIG_OK','HW_PERMIT'],'CLEAR_N','C61')
u=put('U25',675.64,142.24);fields(u,675.64,119.38);bypass(u,5,['C62'])
for p,n in [(1,'Reset'),(2,'GND'),(3,'+3.3V'),(4,'ARMED'),(6,'CLEAR_N')]:named(u,p,n,'down' if p==2 else 'right' if p==4 else 'left')
pull('R26','Reset',617.22,162.56);pull('R32','ARMED',718.82,162.56)
observe('ARMED','ARMED_MON',675.64,198.12)
single('U26',675.64,248.92,['ARMED','ANDOut'],'Blanking','C63')
observe('ANDOut','ANDOut_MON',637.54,290.83)
observe('Blanking','Blanking_MON',718.82,290.83)
u=put('Q1',703.58,370.84);fields(u,721.36,363.22)
z=passive('R','100',665.48,370.84,True,'R33');named(z,1,'ARMED');link(z,2,u,1)
m=pp(u,1);z=passive('R','10k',m[0]-10.16,393.7,ref='R34');wire(m,(m[0]-10.16,m[1]),pp(z,1));named(z,2,'GND','down')
named(u,2,'GND','down');named(u,3,'SSR_RETURN','right')
note('ARMED -> R33 -> grille Q1 : liaison explicite',607.06,429.26)
for ref,n,x,y in [('TP7','ARMED',617.22,459.74),('TP9','CLEAR_N',655.32,459.74),('TP10','GND',693.42,459.74),('TP11','Analog1',731.52,459.74),('TP12','Analog2',769.62,459.74),('TP13','RF_SENSE_BIASED',617.22,492.76),('TP14','VBIAS_RF',685.8,492.76),('TP15','OV_TRIP',754.38,492.76)]:tp(ref,n,x,y)
note('Budgets non effacables par ARM ; historique perdu hors tension.',15.24,579.12)

# Tomco interface keeps GATE and the independent shutdown contacts.
select('interface_tomco.kicad_sch','A3',True)
note('INTERFACE TOMCO - GATE / SHUTDOWN / STATUS',15.24,15.24,1.8)
single('U3',68.58,53.34,['WD_OK','Out'],'ANDOut','C8')
single('U27',167.64,53.34,['TXgateIn','Blanking'],'TOMCO_GATE_DRV','C65')
# AHCT driver is powered by 5V, not the 3V3 default of single().
for n in k.kids(r,'symbol'):
    if k.prop(n,'Reference')[2].startswith('#') and k.get(n,'lib_id')[1]=='power:+3.3V':
        # Only U27 bypass supply has x=167.64; convert this supply symbol.
        a=k.get(n,'at')
        if abs(float(a[1])-167.64)<.01:
            k.get(n,'lib_id')[1]=k.Q('power:+5V');k.prop(n,'Value')[2]=k.Q('+5V')
z=passive('R','33',207.01,53.34,True,'R35');link(sch.syms['U27'],4,z,1);named(z,2,'TXgateOut','right')
for ref,n,x,pin in [('R36','TXgateIn',125.73,1),('R37','TXgateOut',241.3,None),('R38','Blanking',144.78,2)]:
    z=pull(ref,n,x,80.01)
    source=pp(sch.syms['U27'],pin) if pin else pp(sch.syms['R35'],2)
    wire(source,(x,source[1]),pp(z,1));dot((x,source[1]))
for ref,n,x in [('J6','TXgateIn',52.07),('J7','TXgateOut',250.19)]:
    s=put(ref,x,104.14);named(s,1,n);named(s,2,'GND','down')
note('INHIBITION SHUTDOWN ET CONTACT STATUS',15.24,124.46)
for ref,dref,x in [('U4','D1',80.01),('U5','D2',189.23)]:
    s=put(ref,x,162.56);fields(s,x,137.16)
    named(s,'A1','+5V','up');named(s,'A2','SSR_RETURN','down')
    d=put(dref,x-25.4,162.56);named(d,1,'+5V','up');named(d,2,'SSR_RETURN','down')
    # The coil, suppression diode and bypass bank share explicit local buses.
    a=pp(s,'A1');b=pp(d,1);wire(a,(a[0],142.24),(b[0],142.24),b)
    a=pp(s,'A2');b=pp(d,2);wire(a,(a[0],182.88),(b[0],182.88),b)
    for p,n in ([('11','TOMCO_AUX5'),('14','TOMCO_SHUTDOWN_N')] if ref=='U4' else [('11','StatusIn'),('14','StatusOut')]):named(s,p,n,'right')
for ref,x,val in [('C14',17.78,'10uF'),('C15',30.48,'100nF')]:
    c=passive('C',val,x,161.29,ref=ref);named(c,1,'+5V','up');named(c,2,'GND','down')
    a=pp(c,1);wire(a,(a[0],142.24),(69.85,142.24));dot((69.85,142.24))
j=put('J13',68.58,215.9);fields(j,68.58,195.58)
for p,n in [(1,'TOMCO_AUX5'),(2,'TOMCO_SHUTDOWN_N'),(3,'TOMCO_GND')]:named(j,p,n)
z=passive('R','1k',97.79,223.52,ref='R39');named(z,1,'TOMCO_SHUTDOWN_N','up');named(z,2,'TOMCO_GND','down')
for ref,x,y,assign in [('J3',162.56,241.3,{2:'RX',3:'TX',5:'GND'}),('J8',250.19,241.3,{1:'StatusIn',2:'StatusOut',9:'GND'})]:
    j=put(ref,x,y);fields(j,x,y-25.4)
    for p in range(1,10):
        if p in assign:named(j,p,assign[p])
        else:sch.nc(j,p)
note('PTT doit rester inactif. SHUTDOWN complete la coupure GATE.',15.24,281.94)

# Root: GPIO readbacks now use isolated nets; retired presence readback pins NC.
select('board_safety.kicad_sch')
for sh in k.kids(r,'sheet'):
    if k.prop(sh,'Sheetfile')[2]=='interface_tomco.kicad_sch':k.prop(sh,'Sheetname')[2]=k.Q('INTERFACE TOMCO')
renames={'V_OV_HI':'V_OV_HI_MON','V_OV_LO':'V_OV_LO_MON','RF_EVENTS':'RF_EVENTS_MON','RF_PRESENT':'RF_PRESENT_MON','OV_TRIP':'OV_TRIP_MON','ARMED':'ARMED_MON','WD_OK':'WD_OK_MON','ANDOut':'ANDOut_MON','Blanking':'Blanking_MON'}
for n in k.kids(r,'global_label')+k.kids(r,'label'):
    if str(n[1]) in renames:n[1]=k.Q(renames[str(n[1])])
def cut_pin(s,p):
    # Root connector stubs contain one continuous wire and one label each.
    a=pp(s,p);front={a};wires=[]
    changed=True
    while changed:
        changed=False
        for w in k.kids(r,'wire'):
            pts=[(float(v[1]),float(v[2])) for v in k.kids(k.get(w,'pts'),'xy')]
            if any(q in front for q in pts) and w not in wires:
                wires.append(w);front.update(pts);changed=True
    for w in wires:r.remove(w)
    for n in list(r):
        if isinstance(n,list) and n[0] in ['global_label','label','junction']:
            at=k.get(n,'at')
            if at and (float(at[1]),float(at[2])) in front:r.remove(n)
    sch.nc(s,p)
cut_pin(sch.syms['J5'],17);cut_pin(sch.syms['J5'],18)

# Existing slow ADC keeps eight channels; channels4/5 now read J2 thresholds.
select('monitoring_adc.kicad_sch')
for n in k.kids(r,'global_label')+k.kids(r,'label'):
    if n[1]=='V_DET_HI':n[1]=k.Q('V_OV2_HI')
    elif n[1]=='V_DET_LO':n[1]=k.Q('V_OV2_LO')

for f in ['board_safety.kicad_sch','detection_rapide.kicad_sch','interverrouillage.kicad_sch','interface_tomco.kicad_sch','monitoring_adc.kicad_sch']:
    usedlibs={str(k.get(s,'lib_id')[1]) for s in k.kids(files[f],'symbol')}
    usedlibs.update(str(k.get(s,'lib_name')[1]) for s in k.kids(files[f],'symbol') if k.get(s,'lib_name'))
    libs=k.get(files[f],'lib_symbols');libs[:]=['lib_symbols',*[s for s in k.kids(libs,'symbol') if str(s[1]) in usedlibs]]
    (k.BASE/f).write_text(k.out(files[f])+'\n',encoding='utf8')
active_refs=set()
for f in paths:
    active_refs|={str(k.prop(s,'Reference')[2]) for s in k.kids(files[f],'symbol') if not str(k.prop(s,'Reference')[2]).startswith('#')}
oldrefs={ref for ref,u in old}
report={'before':len(oldrefs),'after':len(active_refs),'removed':sorted(oldrefs-active_refs),'added':sorted(active_refs-oldrefs),'bounds':bound_manifest,'readbacks':readbacks}
Path('tmp/simplification_manifest.json').write_text(json.dumps(report,indent=2),encoding='utf8')
print(f"Simplified {len(oldrefs)} -> {len(active_refs)} physical parts; "
      f"{len(report['removed'])} removed, {len(report['added'])} added; six sheets retained.")
