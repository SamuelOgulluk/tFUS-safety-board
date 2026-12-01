"""Verify the simplified exported circuit, passive limits and latch sequences.

Not an analog/RF bench validation. Component/error assumptions are explicit.
"""
from pathlib import Path
import itertools,json,math,xml.etree.ElementTree as E

root=E.parse('tmp/simplified.xml').getroot()
before=E.parse('tmp/before_simplification_20261023/autonomy_after.xml').getroot()
comps={c.get('ref'):c for c in root.findall('./components/comp')}
old={c.get('ref'):c for c in before.findall('./components/comp')}
members={};pn={}
for n in root.findall('./nets/net'):
    name=n.get('name').rsplit('/',1)[-1];nodes={(p.get('ref'),p.get('pin')) for p in n.findall('node')}
    assert name not in members,name
    members[name]=nodes
    for p in nodes:pn[p]=name
def net(r,p):return pn[(r,str(p))]
def expect(r,p,n):assert net(r,p)==n,(r,p,net(r,p),n)
manifest=json.loads(Path('tmp/simplification_manifest.json').read_text())
assert len(comps)==306 and len(old)==332
assert len([r for r in manifest['removed'] if r.startswith('U')])==13
# Preserve the RMS and slow ADC internal pin partitions (CH4/5 source names
# intentionally change from presence thresholds to reflected-OV thresholds).
protected={r for r,c in old.items() if any(t in c.find('sheetpath').get('names','') for t in ['MESURES RMS','MONITORING ADC'])}
protected|={'TP11','TP12'}
def partitions(doc):
    return {frozenset((p.get('ref'),p.get('pin')) for p in n.findall('node') if p.get('ref') in protected) for n in doc.findall('./nets/net')} - {frozenset()}
assert partitions(before)==partitions(root),'RMS or internal ADC connectivity changed'
for ref in old.keys()&comps.keys():
    assert set(old[ref].findtext('tstamps').split())==set(comps[ref].findtext('tstamps').split()),ref
    assert old[ref].findtext('footprint')==comps[ref].findtext('footprint'),ref
    if ref not in ['R15','R16','R17','R18','R66','R67','C93','C94']:
        assert old[ref].findtext('value')==comps[ref].findtext('value'),ref
for ref in ['U2','U19','U20','U36','U37','U39','U40','U41','U42','U52','U55','U56','U57']:assert ref not in comps

expected={
 'U17':{1:'VREF_2V5',2:'DAC_J1_HI',3:'DAC_J1_LO',4:'DAC_J2_HI',5:'DAC_J2_LO',6:'GND',7:'+5V',8:'+3.3V',9:'GND',10:'+3.3V',11:'DAC_LDAC_N',12:'DAC_CS_N',13:'SPI2_SCK',14:'SPI2_MOSI',15:'SPI2_MISO',16:'+3.3V',17:'GND'},
 'U38':{1:'+5V',2:'HW_REF2V5',3:'GND'},'R13':{1:'HW_REF2V5',2:'VBIAS_RF'},'R14':{1:'VBIAS_RF',2:'GND'},
 'U13':{1:'RF_CMP',2:'V_OV_HI',3:'V_OV_LO',4:'RF_CMP',5:'GND',8:'+3.3V'},
 'U14':{1:'RF_CMP',2:'V_DET_HI',3:'V_DET_LO',4:'RF_CMP',5:'GND',8:'+3.3V'},
 'U33':{1:'RF2_CMP',2:'V_OV2_HI',3:'V_OV2_LO',4:'RF2_CMP',5:'GND',8:'+3.3V'},
 'U43':{1:'+3.3V',10:'+3.3V',3:'+3.3V',6:'+3.3V',5:'GND',11:'GND',7:'WD',8:'WD_OK'},
 'U44':{1:'HW_SUPPLY_OK',2:'GND',3:'+3.3V',6:'+3.3V'},'U45':{1:'HW_SUPPLY_OK',2:'GND',3:'+3.3V',6:'+3.3V'},
 'U46':{1:'RF_EVENTS',2:'GND',4:'GND',5:'+3.3V',6:'RF_PRESENT'},
 'U48':{1:'HW_RF_ACTIVITY',2:'GND',5:'+3.3V',6:'HW_PULSE_TRIP'},
 'U49':{1:'HW_RF_ACTIVITY',2:'GND',5:'+3.3V',6:'HW_TRAIN_HOLD'},
 'U50':{1:'HW_TRAIN_ACTIVITY',2:'GND',5:'+3.3V',6:'HW_TRAIN_TRIP'},
 'U51':{1:'HW_SHORT_OK',3:'HW_SHORT_LIMIT',4:'GND',5:'HW_LONG_LIMIT',7:'HW_LONG_OK',8:'+3.3V'},
 'U58':{1:'HW_ACK',2:'GND',3:'HW_MASTER_D',4:'HW_PERMIT',5:'+3.3V',6:'HW_CLEAR_N'},
 'U24':{1:'HEALTH_OK',3:'CONFIG_OK',6:'HW_PERMIT',4:'CLEAR_N'},
 'U25':{1:'Reset',2:'GND',3:'+3.3V',4:'ARMED',5:'+3.3V',6:'CLEAR_N'},
 'U27':{1:'TXgateIn',2:'Blanking',3:'GND',4:'TOMCO_GATE_DRV',5:'+5V'},
 'R33':{1:'ARMED'},'Q1':{2:'GND',3:'SSR_RETURN'},
 'U4':{'A1':'+5V','A2':'SSR_RETURN',11:'TOMCO_AUX5',14:'TOMCO_SHUTDOWN_N'},
 'U5':{'A1':'+5V','A2':'SSR_RETURN',11:'StatusIn',14:'StatusOut'},
 'D1':{1:'+5V',2:'SSR_RETURN'},'D2':{1:'+5V',2:'SSR_RETURN'},
 'C14':{1:'+5V',2:'GND'},'C15':{1:'+5V',2:'GND'},
 'J5':{13:'V_OV_HI_MON',15:'V_OV_LO_MON',25:'RF_EVENTS_MON',26:'RF_PRESENT_MON',29:'OV_TRIP_MON',30:'ARMED_MON'},
 'J9':{13:'WD_OK_MON',15:'ANDOut_MON',19:'Blanking_MON'},
 'J16':{3:'V_OV2_HI_ADC',4:'V_OV2_LO_ADC',5:'OV2_TRIP_MON'},
 'R44':{1:'V_OV2_HI'},'R45':{1:'V_OV2_LO'},
}
for ref,ps in expected.items():
    for p,n in ps.items():expect(ref,p,n)
assert net('R33',2)==net('Q1',1) and net('Q1',1)!=net('R33',1)
for ref,p in [('J5',17),('J5',18),('J16',1)]:assert net(ref,p).startswith('unconnected-')
expect('U29',3,'Analog1');expect('U29',5,'Analog2')
assert net('R40',1)==net('U29',1) and net('R41',1)==net('U29',7)
for ref,n in [('R42','V_OV_HI'),('R43','V_OV_LO')]:expect(ref,1,n)
for name in ['V_OV_HI','V_OV_LO','V_OV2_HI','V_OV2_LO','RF_EVENTS','RF_PRESENT','OV_TRIP','ARMED','WD_OK','ANDOut','Blanking','HW_CLEAR_N','HW_ACK','HW_REF2V5']:
    assert not any(r in ['J5','J9','J16'] for r,p in members[name]),name
assert {('U31','4'),('R57','1'),('U47','2')}==members['HW_GATE_ACTUAL']
fps=Path('C:/Program Files/KiCad/10.0/share/kicad/footprints')
for ref,c in comps.items():
    family,name=c.findtext('footprint').split(':')
    assert (fps/(family+'.pretty')/(name+'.kicad_mod')).exists(),ref

def resistance(ref):
    v=comps[ref].findtext('value');return float(v.rstrip('kM'))*({'k':1e3,'M':1e6}.get(v[-1],1))
def bridges(a,b):
    return [r for r,c in comps.items() if r.startswith('R') and {net(r,1),net(r,2)}=={a,b}]
# Check that every MCU readback has its own series isolation and correct value.
for item in manifest['readbacks']:
    assert bridges(item['threshold'],item['monitor'])==[item['series']]
    assert resistance(item['series'])==100000
for n in ['RF_EVENTS','RF_PRESENT','OV_TRIP','ARMED','WD_OK','ANDOut','Blanking','OV2_TRIP']:
    refs=bridges(n,n+'_MON');assert len(refs)==1 and resistance(refs[0])==(10000 if n=='RF_EVENTS' else 47000),(n,refs)
# Even with the board3V3 rail dead and the MCU monitor GPIO high, the 5V
# AHCT blank input stays below its 0.8V VIL bound through its local 10k pull.
assert 3.6*resistance('R38')/(47000+resistance('R38'))<.8

# Full passive network corner enumeration, directly using the exported parts.
# Vref ±1.5% is an engineering envelope to qualify, not an exposure limit.
# DAC active -0.3..5.8 V OR floating; MCU readback -0.3..3.6 V;
# all four resistors ±0.5% effective (0.1% initial + drift allowance),
# aggregate current injection ±2uA at threshold.
# A separate ±12mV engineering allowance includes comparator offset/hysteresis.
corners=0;limits={}
for item in manifest['bounds']:
    name=item['name'];obs=next(d for d in manifest['readbacks'] if d['threshold']==name)
    rd,rv,rg,ro=[resistance(x) for x in [item['dac'],item['ref'],item['gnd'],obs['series']]]
    assert net(item['dac'],2)==name and net(item['ref'],2)==name and net(item['gnd'],1)==name
    expect(item['ref'],1,'HW_REF2V5');expect(item['gnd'],2,'GND')
    values=[]
    for ts in itertools.product([.995,1.005],repeat=4):
        gd,gv,gg,go=[1/(a*b) for a,b in zip([rd,rv,rg,ro],ts)]
        for vref,vdac,vgpio,current in itertools.product([2.4625,2.5375],[-.3,5.8,None],[-.3,3.6],[-2e-6,2e-6]):
            v=(gv*vref+(gd*vdac if vdac is not None else 0)+go*vgpio+current)/(gv+gg+go+(gd if vdac is not None else 0))
            values.append(v);corners+=1
    lo,hi=min(values),max(values);limits[name]={'pin_min':lo,'pin_max':hi,'engineering_trip_min':lo-.012,'engineering_trip_max':hi+.012}
    if item['high']:assert hi+.012<1.747,(name,hi)
    else:assert lo-.012>.753,(name,lo)
    # The new transfer, nominal 0..5V, with GPIO high impedance.
    nominal=lambda vd:(2.5/rv+vd/rd)/(1/rv+1/rd+1/rg)
    limits[name]['nominal_0V']=nominal(0);limits[name]['nominal_5V']=nominal(5)

# Evaluate gates by the actual exported pins, including old gates reused.
gates=[]
def gate(ref,ins,out,op):gates.append(([net(ref,p) for p in ins],net(ref,out),op))
for ref in ['U3','U15','U16','U21','U22','U23','U24','U26','U27','U34','U35']:
    v=comps[ref].findtext('value')
    if '1G11' in v:gate(ref,[1,3,6],4,all)
    elif '1G04' in v:gate(ref,[2],4,lambda xs:not xs[0])
    elif '1G32' in v:gate(ref,[1,2],4,any)
    elif '1G08' in v:gate(ref,[1,2],4,all)
    else:raise AssertionError((ref,v))
for ps,op in [([1,2],3),([4,5],6),([9,10],8),([12,13],11)]:gate('U47',ps,op,any)
for ps,op in [([1,2,13],12),([3,4,5],6),([9,10,11],8)]:gate('U54',ps,op,all)
for ip,op in [(1,2),(3,4),(5,6),(9,8),(11,10),(13,12)]:gate('U53',[ip],op,lambda xs:not xs[0])
gate('U31',[3],4,all)
for r in ['R35','R55']:gates.append(([net(r,1)],net(r,2),all))
def comb(inp,master=True,armed=True):
    d={'GND':False,'+3.3V':True,'+5V':True,'HW_PERMIT':master,'ARMED':armed,**inp}
    for _ in range(12):
        for ps,out,op in gates:
            if all(p in d for p in ps):d[out]=bool(op([d[p] for p in ps]))
    return d
healthy={'PWR5_OK':True,'HW_SUPPLY_OK':True,'WD_OK':True,'HW_SHORT_OK':True,'HW_LONG_OK':True,'HW_CAL_OK':True,
         'HW_PULSE_TRIP':False,'HW_TRAIN_TRIP':False,'CONFIG_VALID':True,'DAC_CS_N':True,'DAC_LDAC_N':True,
         'Out':False,'TXgateIn':False,'RF_PRESENT':False,'HW_TRAIN_HOLD':False,'HW_ACK_RC':False}
compoutputs=[net(ref,p) for ref in ['U13','U33'] for p in [7,6]]
presenceoutputs=[net('U14',p) for p in [7,6]]
healthy.update({n:False for n in compoutputs+presenceoutputs})
faults=['PWR5_OK','HW_SUPPLY_OK','WD_OK','HW_SHORT_OK','HW_LONG_OK','HW_CAL_OK','HW_PULSE_TRIP','HW_TRAIN_TRIP']+compoutputs
cases=0
for bits in itertools.product([False,True],repeat=len(faults)):
    inp={**healthy,'Out':True,'TXgateIn':True}
    for k,b in zip(faults,bits):inp[k]=healthy[k]^b
    o=comb(inp);assert o['HW_CLEAR_N']==(not any(bits)),(bits,o)
    # Both latches clear, emission and the SSR switch are released.
    if any(bits):
        o=comb(inp,False,False);assert not o['TOMCO_GATE_DRV'] and not o['ARMED']
    cases+=1
def step(inp,q,armed,old_ack,old_arm,ack,arm):
    o=comb(inp,q,armed)
    if not o['HW_CLEAR_N']:q=False
    elif ack and not old_ack:q=o['HW_MASTER_D']
    o=comb(inp,q,armed)
    if not o['CLEAR_N']:armed=False
    elif arm and not old_arm:armed=True
    return q,armed,ack,arm,comb(inp,q,armed)
o=comb(healthy,False,False);assert o['HW_CLEAR_N'] and not o['CLEAR_N'] and o['HW_MASTER_D']
for fault in faults:
    q,a,ac,ar,o=step(healthy,False,False,False,False,True,False);assert q and not a
    q,a,ac,ar,o=step(healthy,q,a,ac,ar,True,True);assert q and a
    bad={**healthy,fault:not healthy[fault],'Out':True,'TXgateIn':True}
    q,a,ac,ar,o=step(bad,q,a,ac,ar,True,True);assert not q and not a and not o['TOMCO_GATE_DRV']
    for arm in [False,True,False,True]:
        q,a,ac,ar,o=step(healthy,q,a,ac,ar,True,arm);assert not q and not a
    q,a,ac,ar,o=step(healthy,q,a,ac,ar,False,False)
    q,a,ac,ar,o=step(healthy,q,a,ac,ar,True,False);assert q and not a
    q,a,ac,ar,o=step(healthy,q,a,ac,ar,True,True);assert q and a
    cases+=1
for busy in ['Out','RF_PRESENT']:
    q,a,*_=step({**healthy,busy:True},False,False,False,False,True,True);assert not q and not a
for cfg in ['CONFIG_VALID','DAC_CS_N','DAC_LDAC_N']:
    q,a,ac,ar,o=step({**healthy,cfg:False},True,True,True,True,True,True)
    assert q and not a and not o['TOMCO_GATE_DRV'] # ordinary config does not demand physical ACK
for p in presenceoutputs:
    assert comb({**healthy,p:True})['RF_EVENTS']
assert comb({**healthy,'Out':True,'TXgateIn':True})['TOMCO_GATE_DRV']

# Timing resistors / DIV code values, and RC pulse train nominal recurrence.
def timer_r(ref):
    rs=[r for r,p in members[net(ref,3)] if r.startswith('R')];assert len(rs)==1;return resistance(rs[0])
timers={ref:div*timer_r(ref)/50000*1e-6 for ref,div in [('U46',1),('U48',512),('U49',4096),('U50',262144)]}
assert timers=={'U46':9.98e-6,'U48':.000596992,'U49':.00999424,'U50':.5505024}
for ref,rt,rb in [('U48',1e6,280000),('U49',1e6,392000),('U50',1e6,681000)]:
    n=net(ref,4);rs=[r for r,p in members[n] if r.startswith('R')];assert sorted(resistance(r) for r in rs)==sorted([rt,rb])
for ref,un,cap in [('U51',1,'C115'),('U51',2,'C116')]:
    assert net(ref,2 if un==1 else 6)==net(cap,1)
    expect(cap,2,'GND')
def rc_peak(tau):
    v=0;peak=0;on=.0005+timers['U46']
    for _ in range(80):
        for _ in range(500):
            v=3.3+(v-3.3)*math.exp(-on/tau);peak=max(peak,v);v*=math.exp(-(.001-on)/tau)
        v*=math.exp(-4.5/tau)
    return peak
peaks={'short':rc_peak(1),'long':rc_peak(4.7)}
assert peaks['short']<.7533 and peaks['long']<.3005
acknet=net('U53',5);assert acknet=='HW_ACK_RC'
rcs=[r for r,p in members[acknet] if r.startswith('R')];caps=[r for r,p in members[acknet] if r.startswith('C')]
assert len(rcs)==1 and resistance(rcs[0])==22000 and caps==['C126']
assert comps['C126'].findtext('value')=='1uF'
def violations(path):
    d=json.loads(Path(path).read_text())
    return {(s['uuid_path'],v['type'],v['severity'],tuple(i['uuid'] for i in v['items'])) for s in d['sheets'] for v in s['violations']}
assert violations('tmp/simplified_erc.json')==violations('tmp/before_simplification_20261023/autonomy_after_erc.json')
result={'parts_before':332,'parts_after':306,'ics_removed':13,'logic_cases':cases,'passive_corners':corners,'thresholds':limits,'timers_seconds':timers,'rc_peaks_V':peaks,'new_erc_violations':0}
Path('tmp/simplified_verification.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
print('Limits: engineering assumptions need analog, RF, power-sequence and amplifier bench qualification; PCB not updated.')
