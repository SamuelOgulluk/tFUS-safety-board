"""Merge RF detection and threshold DACs with connected, local component groups.

Preserves physical component UUIDs and pin connectivity; exports are verified
separately against tmp/before_merge_fast.xml before retiring the source sheets.
"""
from pathlib import Path
import copy, shutil, sys
import kicad_edit as k

base=k.BASE; snap=Path('tmp/before_merge_fast_20261023')
if '--from-snapshot' not in sys.argv:
    assert not snap.exists(), 'Use the saved snapshot explicitly for layout iterations'
    snap.mkdir()
    for p in base.glob('*.kicad_*'):
        if p.is_file():shutil.copy2(p,snap/p.name)
    shutil.copy2(base/'board_safety.net',snap/'board_safety.net')
else:assert snap.exists()
names=['fast_detection.kicad_sch','seuils_stm32.kicad_sch','protection_j2.kicad_sch']
roots={f:k.parse((snap/f).read_text(encoding='utf8')) for f in names}
main=k.parse((snap/'board_safety.kicad_sch').read_text(encoding='utf8'))
rid=str(k.get(main,'uuid')[1])
sheet=next(s for s in k.kids(main,'sheet') if k.prop(s,'Sheetfile')[2]==names[0])
path='/'+rid+'/'+str(k.get(sheet,'uuid')[1])
symbols={};libs={}
for root in roots.values():
    for lib in k.kids(k.get(root,'lib_symbols'),'symbol'):libs[str(lib[1])]=copy.deepcopy(lib)
    for s in k.kids(root,'symbol'):
        ref=str(k.prop(s,'Reference')[2])
        if not ref.startswith('#'):
            assert ref not in symbols,ref
            symbols[ref]=copy.deepcopy(s)
r=roots[names[0]]
r[:]=[n for n in r if not isinstance(n,list) or n[0] in ['version','generator','generator_version','uuid','paper','lib_symbols','title_block']]
k.get(r,'paper')[1]=k.Q('A3')
k.get(r,'lib_symbols')[:]=['lib_symbols',*libs.values()]
sch=k.Sch(r,path,names[0]);placed=set();powercount=30000

def field(s,key,x,y,justify=None,hide=False):
    p=k.prop(s,key);angle=float(k.get(s,'at')[3]);ref=str(k.prop(s,'Reference')[2])
    textangle=angle%180 if ref.startswith(('R','C')) else 0
    k.get(p,'at')[:]=k.at(x,y,textangle)
    e=k.get(p,'effects');e[:]=[v for v in e if not k.tag(v,'justify')]
    if justify:e.append(['justify',justify])
    if hide:
        h=k.get(p,'hide')
        if h:h[1]='yes'
        else:p.insert(4,['hide','yes'])

def place(ref,x,y,angle=0):
    assert ref not in placed,ref
    placed.add(ref);s=symbols[ref];a=k.get(s,'at');dx=x-float(a[1]);dy=y-float(a[2])
    a[:]=k.at(x,y,angle)
    for p in k.kids(s,'property'):
        at=k.get(p,'at')
        if at:at[1:3]=[k.num(float(at[1])+dx),k.num(float(at[2])+dy)]
    for project in k.kids(k.get(s,'instances'),'project'):
        for instpath in k.kids(project,'path'):instpath[1]=k.Q(path)
    r.append(s);sch.syms[ref]=s
    if ref.startswith(('R','C')):
        if angle%180==0:
            field(s,'Reference',x+2.54,y-1.27,'left');field(s,'Value',x+2.54,y+1.27,'left')
        else:
            field(s,'Reference',x,y-5.08);field(s,'Value',x,y-2.54)
    elif ref.startswith('TP'):
        field(s,'Reference',x+2.54,y-3.81,'left');field(s,'Value',x+2.54,y-1.27,'left',True)
    else:
        field(s,'Reference',x,y-15.24);field(s,'Value',x,y-12.7)
    return s

def pp(ref,pin):return sch.pp(sch.syms[ref],pin)
def wire(*points):
    for a,b in zip(points,points[1:]):
        assert abs(a[0]-b[0])<1e-6 or abs(a[1]-b[1])<1e-6,(a,b)
        sch.wire(a,b)
def dot(p):sch.dot(p)
def label(name,p,angle=0):sch.label(name,p,angle)
def power(name,p,angle=0):
    global powercount
    powercount+=1
    s=sch.add('power:'+name,'#PWR'+str(powercount),name,*p,angle=angle)
    field(s,'Reference',*p,hide=True)
    direction=angle if name=='GND' else (angle+180)%360
    dx,dy={0:(0,5.08),90:(6.35,0),180:(0,-5.08),270:(-6.35,0)}[direction]
    field(s,'Value',p[0]+dx,p[1]+dy,justify='left' if dx>0 else 'right' if dx<0 else None)
    k.get(k.prop(s,'Value'),'at')[3]=str(angle%180)
def net(ref,pin,name,d='left',length=3.81):
    a=pp(ref,pin);dx,dy={'left':(-length,0),'right':(length,0),'up':(0,-length),'down':(0,length)}[d]
    b=(a[0]+dx,a[1]+dy);wire(a,b)
    if name in ['GND','+5V','+3.3V']:
        angle=({'left':270,'right':90,'down':0,'up':180} if name=='GND' else {'left':90,'right':270,'up':0,'down':180})[d]
        power(name,b,angle)
    else:label(name,b,180 if d=='left' else 0)
    return b
def cap_ground(ref,powerpin=1):net(ref,3-powerpin,'GND','right',2.54)
def bypass(ref,pin,caps,rail,top,offset=12.7):
    p=pp(ref,pin);wire(p,(p[0],top));power(rail,(p[0],top-2.54));wire((p[0],top),(p[0],top-2.54))
    for i,(cap,powerpin) in enumerate(caps):
        y=top+7.62*i
        place(cap,p[0]+offset,y,90 if powerpin==1 else 270)
        wire((p[0],y),pp(cap,powerpin));dot((p[0],y));cap_ground(cap,powerpin)
def title(t,x,y):sch.text(t,x,y,1.27)
def chipfields(ref,x,y):
    s=sch.syms[ref];field(s,'Reference',x,y);field(s,'Value',x,y+2.54)

sch.text('DETECTION RAPIDE RF - J1/J2, PRESENCE ET SEUILS DAC',15.24,15.24,1.8)

# Both input buffers use the existing connected-chain presentation.
def buffer(x,ic,couple,series,bias,iso,caps,raw,sense,buf,cmp,titletext,tp=None):
    y=52.07;title(titletext,x-64.77,25.4)
    place(ic,x,y);chipfields(ic,x+12.7,y-7.62)
    place(couple,x-54.61,y-2.54,90);place(series,x-39.37,y-2.54,90)
    net(couple,1,raw,'left',6.35);wire(pp(couple,2),pp(series,1))
    node=(x-22.86,y-2.54);wire(pp(series,2),node,pp(ic,3));dot(node)
    label(sense,(node[0],node[1]-2.54),90);wire(node,(node[0],node[1]-2.54))
    place(bias,node[0],y+12.7,0);wire(node,pp(bias,1));net(bias,2,'VBIAS_RF','down',3.81)
    place(iso,x+25.4,y,90)
    fb=(x+12.7,y);wire(pp(ic,6),fb,pp(iso,1));dot(fb)
    b=pp(ic,2);wire(fb,(fb[0],y+15.24),(b[0]-2.54,y+15.24),(b[0]-2.54,b[1]),b)
    label(buf,(fb[0],y+2.54));net(iso,2,cmp,'right',5.08)
    wire(fb,(fb[0],y+2.54))
    bypass(ic,7,[(caps[0],1),(caps[1],1)],'+5V',y-22.86)
    net(ic,4,'GND','down',2.54)
    for pin in [1,5,8]:sch.nc(sch.syms[ic],pin)
    if tp:
        p=pp(iso,2);place(tp,p[0]+5.08,p[1]);wire(p,pp(tp,1));dot(pp(tp,1))
buffer(90.17,'U12','C40','R11','R12','R10',['C35','C32'],'RF_J1','RF_SENSE_BIASED','RF_BUF','RF_CMP','CONDITIONNEMENT J1 - INCIDENT')
buffer(219.71,'U32','C81','R60','R61','R62',['C83','C82'],'RF_J2','RF2_SENSE_BIASED','RF2_BUF','RF2_CMP','CONDITIONNEMENT J2 - REFLECHI','TP29')

# Shared bias has its divider, capacitors and test point together.
title('REFERENCE COMMUNE 1,25 V',284.48,25.4)
place('R13',297.18,40.64,180);place('R14',297.18,63.5,180)
mid=(297.18,52.07);wire(pp('R13',1),mid,pp('R14',2));dot(mid)
net('R13',2,'VREF_2V5','up',3.81);net('R14',1,'GND','down',2.54);label('VBIAS_RF',mid,180)
for ref,x in [('C42',312.42),('C41',327.66)]:
    place(ref,x,63.5);wire(mid,(x,mid[1]),pp(ref,1));dot((x,mid[1]));net(ref,2,'GND','down',2.54)
place('TP6',335.28,52.07);wire(mid,pp('TP6',1));dot((327.66,52.07))

# Three comparator windows, each with attached threshold RCs and bypasses.
def window(x,ic,orr,caps,orcap,filtercaps,tps,hi,lo,rf,out,heading,posname=None,negname=None):
    y=137.16;ox=x+40.64
    title(heading,x-45.72,96.52)
    place(ic,x,y);place(orr,ox,y)
    chipfields(ic,x-17.78,113.03);chipfields(orr,ox+12.7,107.95)
    net(ic,1,rf,'left');net(ic,4,rf,'left');net(ic,5,'GND','down',2.54)
    bypass(ic,8,[(caps[0],1),(caps[1],1)],'+3.3V',107.95)
    for pin,cap,tp,name,cx,cy in [(2,filtercaps[0],tps[0],hi,x-39.37,156.21),(3,filtercaps[1],tps[1],lo,x-24.13,168.91)]:
        p=pp(ic,pin);node=(cx,p[1]);place(cap,cx,cy)
        wire(p,node,pp(cap,1));net(cap,2,'GND','down',2.54)
        label(name,node,180);place(tp,*node);dot(node)
    for ip,op,mx,name in [(7,1,x+22.86,posname),(6,2,x+27.94,negname)]:
        a=pp(ic,ip);b=pp(orr,op);wire(a,(mx,a[1]),(mx,b[1]),b)
        if name:label(name,(mx,a[1]))
    bypass(orr,5,[(orcap,2 if orcap=='C39' else 1)],'+3.3V',121.92)
    net(orr,3,'GND','down',2.54);net(orr,4,out,'right',5.08)
window(68.58,'U13','U15',['C36','C33'],'C38',['C47','C48'],['TP1','TP2'],'V_OV_HI','V_OV_LO','RF_CMP','OV1_TRIP','DEPASSEMENT J1')
window(195.58,'U14','U16',['C37','C34'],'C39',['C49','C50'],['TP3','TP4'],'V_DET_HI','V_DET_LO','RF_CMP','RF_EVENTS','PRESENCE RF J1')
window(330.2,'U33','U34',['C85','C84'],'C86',['C91','C92'],['TP27','TP28'],'V_OV2_HI','V_OV2_LO','RF2_CMP','OV2_TRIP','DEPASSEMENT J2','OV2_POS','OV2_NEG')
# The J2 test point is directly on its OR output.
p=pp('U34',4);place('TP30',p[0]+5.08,p[1]);wire(p,pp('TP30',1));dot(pp('TP30',1))

# The common trip and CS qualification are complete local logic groups.
title('DEFAUT COMMUN',350.52,43.18)
place('U35',370.84,83.82);chipfields('U35',370.84,55.88)
bypass('U35',5,[('C87',1)],'+3.3V',68.58)
net('U35',1,'OV1_TRIP');net('U35',2,'OV2_TRIP');net('U35',3,'GND','down',2.54);net('U35',4,'OV_TRIP','right',5.08)
title('VALIDATION DAC',340.36,175.26)
place('U37',350.52,200.66);chipfields('U37',393.7,181.61)
bypass('U37',5,[('C95',1)],'+3.3V',185.42)
net('U37',1,'DAC_CS_N');net('U37',2,'DAC2_CS_N');net('U37',3,'GND','down',2.54);net('U37',4,'DAC_ALL_CS_N','right',5.08)

# Existing four-channel DAC: compact connected bypasses, pulls and output Rs.
title('SEUILS J1 / PRESENCE - DAC80504',15.24,187.96)
place('U17',95.25,234.95);chipfields('U17',132.08,207.01)
bypass('U17',7,[('C45',1),('C44',1)],'+5V',199.39,15.24)
# VIO bypass goes to the left so it cannot cross the VDD bypasses.
p=pp('U17',16);bus=(p[0],207.01);wire(p,bus);power('+3.3V',(bus[0],bus[1]-2.54));wire(bus,(bus[0],bus[1]-2.54))
place('C43',p[0]-12.7,bus[1],270);wire(bus,pp('C43',2));dot(bus);net('C43',1,'GND','left',2.54)
for pin,name in [(8,'+3.3V'),(9,'GND'),(10,'+3.3V')]:net('U17',pin,name,'left')
for pin in [6,17]:
    p=pp('U17',pin);wire(p,(p[0],257.81),(95.25,257.81))
dot((95.25,257.81));power('GND',(95.25,257.81))
for pin,ref,name in [(2,'R15','V_OV_HI'),(3,'R16','V_OV_LO'),(4,'R17','V_DET_HI'),(5,'R18','V_DET_LO')]:
    p=pp('U17',pin);place(ref,127,p[1],90);wire(p,pp(ref,1));net(ref,2,name,'right',7.62)
    s=sch.syms[ref];field(s,'Reference',121.92,p[1]-1.27,'right');field(s,'Value',132.08,p[1]-1.27,'left')
net('U17',15,'SPI2_MISO','right')
p=pp('U17',1);place('C46',127,266.7);node=(127,p[1]);wire(p,node,pp('C46',1));net('C46',2,'GND','down',2.54)
place('TP5',147.32,p[1]);wire(node,pp('TP5',1));label('VREF_2V5',pp('TP5',1));dot(node)
for ref,x,y,pin,rail in [('R29',62.23,234.95,11,'+3.3V'),('R28',39.37,264.16,12,'+3.3V'),('R31',54.61,264.16,14,'GND'),('R30',69.85,264.16,13,'GND')]:
    if ref=='R29':
        place(ref,x,y,270);wire(pp('U17',pin),pp(ref,1));net(ref,2,rail,'left',2.54)
        node=pp(ref,1);label('DAC_LDAC_N',(node[0],node[1]-5.08),90);wire(node,(node[0],node[1]-5.08))
    else:
        place(ref,x,y,180 if ref=='R31' else 0);p=pp('U17',pin);node=(x,p[1]);wire(p,node,pp(ref,2 if ref=='R31' else 1));dot(node);net(ref,1 if ref=='R31' else 2,rail,'down',2.54)
        name={12:'DAC_CS_N',14:'SPI2_MOSI',13:'SPI2_SCK'}[pin];label(name,node,180)

# J2 DAC: attached supply/reference bypasses, pull-up, output and ADC filters.
title('SEUILS J2 - DAC8552 / RELECTURE ADC',177.8,187.96)
place('U36',215.9,236.22);chipfields('U36',193.04,214.63)
bypass('U36',1,[('C89',1),('C88',1)],'+5V',207.01,20.32)
p=pp('U36',2);node=(p[0],222.25);wire(p,node);label('VREF_2V5',node,90)
place('C90',231.14,222.25,90);wire(node,pp('C90',1));dot(node);net('C90',2,'GND','right',2.54)
net('U36',8,'GND','down',2.54);net('U36',6,'SPI2_SCK');net('U36',7,'SPI2_MOSI')
place('R65',187.96,261.62);p=pp('U36',5);node=(187.96,p[1]);wire(p,node,pp('R65',1));dot(node);label('DAC2_CS_N',node,180);net('R65',2,'+3.3V','down',2.54)
for pin,series,adc,cap,y,name,rawname,adcname,mx in [
    (4,'R63','R66','C93',224.79,'V_OV2_HI','OV2_DAC_HI','V_OV2_HI_ADC',228.6),
    (3,'R64','R67','C94',255.27,'V_OV2_LO','OV2_DAC_LO','V_OV2_LO_ADC',231.14)]:
    place(series,243.84,y,90);place(adc,266.7,y,90)
    if series=='R63':field(sch.syms[series],'Value',243.84,y+2.54)
    p=pp('U36',pin);wire(p,(mx,p[1]),(mx,y),pp(series,1))
    mid=(255.27,y);wire(pp(series,2),mid,pp(adc,1));dot(mid);label(name,mid,90)
    place(cap,283.21,y+12.7);node=(283.21,y);wire(pp(adc,2),node,pp(cap,1));dot(node)
    net(cap,2,'GND','down',2.54);label(adcname,node)

# Connector and pin annotations remain together, outside the title block.
place('J16',367.03,236.22);chipfields('J16',367.03,219.71)
for pin,name,gpio in [(1,'DAC2_CS_N','PB2'),(2,'GND','GND'),(3,'V_OV2_HI_ADC','PC4'),(4,'V_OV2_LO_ADC','PC5'),(5,'OV2_TRIP','PB1'),(6,'GND','GND')]:
    net('J16',pin,name,'left',5.08);p=pp('J16',pin);sch.text(gpio,372.11,p[1],1)
sch.text('OV_TRIP -> arret memorise. Nouveau front ARM requis apres defaut.',15.24,283.21,1)
assert placed==set(symbols),(set(symbols)-placed,placed-set(symbols))
sch.save()

# Retain the original DETECTION RAPIDE RF sheet identity and main-page template.
for s in list(k.kids(main,'sheet')):
    if k.prop(s,'Sheetfile')[2] in names[1:]:main.remove(s)
positions={'rms_measurement.kicad_sch':(175.26,60.96,'2'),'fast_detection.kicad_sch':(175.26,81.28,'3'),
           'interlock.kicad_sch':(175.26,101.6,'4'),'interface_tomco.kicad_sch':(175.26,121.92,'5'),
           'monitoring_adc.kicad_sch':(17.78,162.56,'6')}
for s in k.kids(main,'sheet'):
    f=str(k.prop(s,'Sheetfile')[2]);x,y,page=positions[f];a=k.get(s,'at');dx=x-float(a[1]);dy=y-float(a[2]);a[1:3]=[k.num(x),k.num(y)]
    for p in k.kids(s,'property'):
        a=k.get(p,'at');a[1:3]=[k.num(float(a[1])+dx),k.num(float(a[2])+dy)]
    for project in k.kids(k.get(s,'instances'),'project'):
        for p in k.kids(project,'path'):k.get(p,'page')[1]=k.Q(page)
(base/'board_safety.kicad_sch').write_text(k.out(main)+'\n',encoding='utf8')
print('Merged',len(placed),'physical component instances into DETECTION RAPIDE RF; six active pages.')
