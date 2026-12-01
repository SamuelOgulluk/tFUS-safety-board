"""Historical regression for the power_average.xml snapshot, not the current revision.

For the current medical audit use hardware/tools/audit_medical.py and its fresh netlist.
Verify the simplified exported circuit, passive limits and latch sequences.

Not an analog/RF bench validation. Component/error assumptions are explicit.
"""
from pathlib import Path
import itertools,json,math,xml.etree.ElementTree as E

root=E.parse('tmp/power_average.xml').getroot()
before=E.parse('tmp/before_power_average_20261023/simplified.xml').getroot()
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
assert len(comps)==298 and len(old)==306
for ref in old.keys()&comps.keys():
    assert set(old[ref].findtext('tstamps').split())==set(comps[ref].findtext('tstamps').split()),ref
    assert old[ref].findtext('value')==comps[ref].findtext('value'),ref
    assert old[ref].findtext('footprint')==comps[ref].findtext('footprint'),ref
for ref in ['U48','U49','U50','C115','C116']:
    assert ref not in comps
assert not any(n in members for n in ['HW_TIME_TRIP','HW_PULSE_TRIP','HW_TRAIN_TRIP','HW_SHORT_OK','HW_LONG_OK'])
expected={
'U59':{1:'GND',2:'AVG_J1_IN',3:'GND',4:'GND',5:'AVG_J1_RMS',6:'GND',7:'+3.3V',8:'GND'},
'U60':{1:'+3.3V',2:'DAC_AVG_CS_N',3:'SPI2_SCK',4:'SPI2_MOSI',5:'GND',6:'HW_REF2V5',7:'GND',8:'DAC_AVG_RAW'},
'U51':{1:'HW_AVG_OK',2:'AVG_J1_RMS',3:'AVG_J1_LIMIT',4:'GND',5:'AVG_J1_IN',6:'AVG_RANGE_LIMIT',7:'HW_AVG_RANGE_TRIP',8:'+3.3V'},
'R128':{1:'VRMS_J1_RAW',2:'AVG_J1_IN'},'R129':{1:'AVG_J1_IN',2:'GND'},'C128':{1:'AVG_J1_RMS',2:'GND'},
'R133':{1:'DAC_AVG_RAW',2:'AVG_J1_LIMIT'},'R134':{1:'HW_REF2V5',2:'AVG_J1_LIMIT'},'R135':{1:'AVG_J1_LIMIT',2:'GND'},
'J5':{2:'Analog1_MCU',4:'Analog2_MCU'},'J16':{1:'DAC_AVG_CS_N'},
'U58':{1:'HW_ACK',3:'HW_MASTER_D',4:'HW_PERMIT',6:'HW_CLEAR_N'},
'U24':{1:'HEALTH_OK',3:'CONFIG_OK',6:'HW_PERMIT',4:'CLEAR_N'},
'U25':{1:'Reset',3:'+3.3V',4:'ARMED',6:'CLEAR_N'},
'U27':{1:'TXgateIn',2:'Blanking',3:'GND',4:'TOMCO_GATE_DRV',5:'+5V'},
'Q1':{2:'GND',3:'SSR_RETURN'},'U4':{'A1':'+5V','A2':'SSR_RETURN',11:'TOMCO_AUX5',14:'TOMCO_SHUTDOWN_N'},
'U8':{11:'VRMS_J1_RAW'},'U29':{3:'Analog1',5:'Analog2'},
}
for ref,ps in expected.items():
    for p,n in ps.items():expect(ref,p,n)
assert net('R136',1)==net('U29',1) and net('R137',1)==net('U29',7)
expect('R136',2,'Analog1_MCU');expect('R137',2,'Analog2_MCU')
assert members['AVG_J1_RMS']=={('U59','5'),('U51','2'),('C128','1')}
for n in ['VRMS_J1_RAW','Analog1','Analog2','AVG_J1_IN','AVG_J1_RMS','AVG_J1_LIMIT','HW_ACK','HW_CLEAR_N']:
    assert not any(r in ['J5','J9','J16'] for r,p in members[n]),n
assert {('U31','4'),('R57','1'),('U47','2')}==members['HW_GATE_ACTUAL']

protected={r for r,c in old.items() if any(t in c.find('sheetpath').get('names','') for t in ['MESURES RMS','MONITORING ADC'])}
def partitions(doc):
    return {frozenset((p.get('ref'),p.get('pin')) for p in n.findall('node') if p.get('ref') in protected) for n in doc.findall('./nets/net')} - {frozenset()}
assert partitions(before)==partitions(root),'Original RMS/slow ADC internal connectivity changed'
oldpn={(p.get('ref'),p.get('pin')):n.get('name').rsplit('/',1)[-1] for n in before.findall('./nets/net') for p in n.findall('node')}
for key,name in oldpn.items():
    if key[0] in ['U12','U13','U14','U15','U16','U17','U32','U33','U34','U35']:
        assert pn[key]==name,(key,name,pn[key])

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
# Vref Â±1.5% is an engineering envelope to qualify, not an exposure limit.
# DAC active -0.3..5.8 V OR floating; MCU readback -0.3..3.6 V;
# all four resistors Â±0.5% effective (0.1% initial + drift allowance),
# aggregate current injection Â±2uA at threshold.
# A separate Â±12mV engineering allowance includes comparator offset/hysteresis.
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
healthy={'PWR5_OK':True,'HW_SUPPLY_OK':True,'WD_OK':True,'HW_AVG_OK':True,'HW_CAL_OK':True,
         'HW_AVG_RANGE_TRIP':False,'CONFIG_VALID':True,'DAC_CS_N':True,'DAC_AVG_CS_N':True,'DAC_LDAC_N':True,
         'Out':False,'TXgateIn':False,'RF_PRESENT':False,'HW_ACK_RC':False}
compoutputs=[net(ref,p) for ref in ['U13','U33'] for p in [7,6]]
presenceoutputs=[net('U14',p) for p in [7,6]]
healthy.update({n:False for n in compoutputs+presenceoutputs})
faults=['PWR5_OK','HW_SUPPLY_OK','WD_OK','HW_AVG_OK','HW_CAL_OK','HW_AVG_RANGE_TRIP']+compoutputs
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
for cfg in ['CONFIG_VALID','DAC_CS_N','DAC_AVG_CS_N','DAC_LDAC_N']:
    q,a,ac,ar,o=step({**healthy,cfg:False},True,True,True,True,True,True)
    assert q and not a and not o['TOMCO_GATE_DRV'] # ordinary config does not demand physical ACK
for p in presenceoutputs:
    assert comb({**healthy,p:True})['RF_EVENTS']
assert comb({**healthy,'Out':True,'TXgateIn':True})['TOMCO_GATE_DRV']


assert resistance('R136')==1000 and resistance('R137')==1000
# Analog power-domain model: Vrms_out^2 exponentially averages normalized VRMS^2.
alpha=resistance('R129')/(resistance('R128')+resistance('R129')+100)
tau=85000*100e-6
assert 8<tau<11
assert .18<alpha<.182
avglimits=[]
for rd,rr,rg,vref,dac in itertools.product([.995,1.005],[.995,1.005],[.995,1.005],[2.4625,2.5375],[-.3,3.6,None]):
    gd=0 if dac is None else 1/(resistance('R133')*rd)
    gr=1/(resistance('R134')*rr);gg=1/(resistance('R135')*rg)
    avglimits.append((gd*(dac or 0)+gr*vref)/(gd+gr+gg))
assert max(avglimits)<.148
# 12mV includes the existing MCP6562 comparator budget, not sensor calibration.
worsttrip=(max(avglimits)+.012)/alpha
assert worsttrip<.89
# A constant raw RMS value below limit stays allowed indefinitely.
# Doubling amplitude quadruples mean-square; duty alone cannot represent this.
limit=.1
assert (alpha*.4)**2<limit**2
assert (alpha*.8)**2>limit**2
for seconds in [1,10,100,10000]:
    low=(alpha*.4)**2*(1-math.exp(-seconds/tau))
    assert low<limit**2
high=(alpha*.8)**2*(1-math.exp(-20/tau))
assert high>limit**2
# Equal 10% duty at two amplitudes produces a fourfold power-domain average.
assert math.isclose((alpha*.8)**2*.1/((alpha*.4)**2*.1),4)
# Falling output voltage has twice the power time constant in the ideal model.
assert math.isclose(math.sqrt(math.exp(-tau/tau)),math.exp(-.5))

def violations(path):
    d=json.loads(Path(path).read_text())
    return {(s['uuid_path'],v['type'],v['severity'],tuple(i['uuid'] for i in v['items'])) for s in d['sheets'] for v in s['violations']}
assert violations('tmp/power_average_erc.json')==violations('tmp/before_power_average_20261023/simplified_erc.json')
result={'parts_before':306,'parts_after':298,'logic_cases':cases,'RF_threshold_corners':corners,'RF_thresholds':limits,'average_threshold_corners':len(avglimits),'average_limit_nominal_V':(.00935,.13276),'average_limit_corner_max_V':max(avglimits),'attenuation':alpha,'power_tau_nominal_s':tau,'worst_raw_RMS_trip_V_before_sensor_error':worsttrip,'new_erc_violations':0,'existing_erc_errors':2}
Path('tmp/power_average_verification.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
print('Schematic verification only; sensor calibration, CAVE/PCB leakage, time constant, RF bandwidth and amplifier extinction require bench qualification.')

