"""Connectivity, asynchronous latch logic, and nominal RC/timer checks.

This is not an analog/RF simulation or a safety certification.
"""
from pathlib import Path
import itertools, json, math, xml.etree.ElementTree as E

before=E.parse('tmp/autonomy_before.xml').getroot()
after=E.parse('tmp/autonomy_after.xml').getroot()
def components(root):return {c.get('ref'):c for c in root.findall('./components/comp')}
old=components(before);new=components(after)
assert old.keys()<=new.keys()
for ref,c in old.items():
    for field in ['value','footprint','tstamps']:assert c.findtext(field)==new[ref].findtext(field),(ref,field)
def partition(root):
    return {frozenset((p.get('ref'),p.get('pin')) for p in n.findall('node')
                     if p.get('ref') in old and (p.get('ref'),p.get('pin'))!=('U22','6'))
            for n in root.findall('./nets/net')} - {frozenset()}
assert partition(before)==partition(after),'Unexpected change to old pin connectivity'
pin={};members={}
for n in after.findall('./nets/net'):
    name=n.get('name').rsplit('/',1)[-1]
    members[name]={(p.get('ref'),p.get('pin')) for p in n.findall('node')}
    for p in members[name]:pin[p]=name
def net(r,p):return pin[(r,str(p))]
def expect(r,p,n):assert net(r,p)==n,(r,p,net(r,p),n)
expected={
    'U22':{6:'HW_RUN_OK'},'U43':{1:'+3.3V',10:'+3.3V',3:'+3.3V',6:'+3.3V',5:'GND',11:'GND',7:'WD',8:'HW_WD_OK'},
    'U38':{1:'+5V',2:'HW_REF2V5',3:'GND'},
    'U39':{1:'RF_CMP',2:'HW_J1_HI',3:'HW_J1_LO',4:'RF_CMP',5:'GND',8:'+3.3V'},
    'U41':{1:'RF2_CMP',2:'HW_J2_HI',3:'HW_J2_LO',4:'RF2_CMP',5:'GND',8:'+3.3V'},
    'U42':{1:'RF_CMP',2:'HW_DET_HI',3:'HW_DET_LO',4:'RF_CMP',5:'GND',8:'+3.3V'},
    'U44':{1:'HW_SUPPLY_OK',2:'GND',3:'+3.3V',5:'+3.3V_SENSE',6:'+3.3V'},
    'U45':{1:'HW_SUPPLY_OK',2:'GND',3:'+3.3V',5:'HW_REF2V5_SENSE',6:'+3.3V'},
    'U46':{1:'HW_DET_TRIP',2:'GND',4:'GND',5:'+3.3V',6:'HW_RF_PRESENT'},
    'U48':{1:'HW_RF_ACTIVITY',2:'GND',5:'+3.3V',6:'HW_PULSE_TRIP'},
    'U49':{1:'HW_RF_ACTIVITY',2:'GND',5:'+3.3V',6:'HW_TRAIN_HOLD'},
    'U50':{1:'HW_TRAIN_ACTIVITY',2:'GND',5:'+3.3V',6:'HW_TRAIN_TRIP'},
    'U51':{1:'HW_SHORT_OK',3:'HW_SHORT_LIMIT',4:'GND',5:'HW_LONG_LIMIT',7:'HW_LONG_OK',8:'+3.3V'},
    'U56':{1:'HW_ACK_RAW',2:'GND',5:'+3.3V',6:'HW_ACK'},
    'U58':{1:'HW_ACK',2:'GND',3:'HW_MASTER_D',4:'HW_PERMIT',5:'+3.3V',6:'HW_CLEAR_N'},
    'U31':{4:'HW_GATE_ACTUAL'},'R57':{1:'HW_GATE_ACTUAL',2:'GATE_OUT_MON'},
    'J17':{1:'+3.3V',2:'HW_CAL_OK'},'SW2':{1:'+3.3V',2:'HW_ACK_RAW'},
}
for ref,ps in expected.items():
    for p,n in ps.items():expect(ref,p,n)
# No MCU-accessible signal may be tied to the guardian configuration/reset.
for n in ['HW_ACK','HW_CLEAR_N','HW_REF2V5','HW_SHORT_LIMIT','HW_LONG_LIMIT','HW_CAL_OK']:
    assert not any(r in ['J5','J9','J16','U17','U36'] for r,p in members[n]),n
assert {('U31','4'),('R57','1'),('U47','2')}==members['HW_GATE_ACTUAL']
fps=Path('C:/Program Files/KiCad/10.0/share/kicad/footprints')
for ref in new.keys()-old.keys():
    family,name=new[ref].findtext('footprint').split(':')
    assert (fps/(family+'.pretty')/(name+'.kicad_mod')).exists(),ref

gates=[]
def gate(ref,ins,out,op):gates.append(([net(ref,p) for p in ins],net(ref,out),op))
for ref in ['U3','U15','U21','U22','U23','U24','U26','U27','U34','U35','U37']:
    value=new[ref].findtext('value')
    if '1G11' in value:gate(ref,[1,3,6],4,all)
    elif '1G04' in value:gate(ref,[2],4,lambda x:not x[0])
    elif '1G08' in value:gate(ref,[1,2],4,all)
    elif '1G32' in value:gate(ref,[1,2],4,any)
    else:raise AssertionError((ref,value))
for ref,c in new.items():
    v=c.findtext('value')
    if v.startswith(('SN74HC32','SN74HC08')):
        for ins,out in [([1,2],3),([4,5],6),([9,10],8),([12,13],11)]:gate(ref,ins,out,any if 'HC32' in v else all)
    elif v.startswith('SN74HC11'):
        for ins,out in [([1,2,13],12),([3,4,5],6),([9,10,11],8)]:gate(ref,ins,out,all)
    elif v.startswith('SN74HC14'):
        for ip,op in [(1,2),(3,4),(5,6),(9,8),(11,10),(13,12)]:gate(ref,[ip],op,lambda x:not x[0])
# Gate telemetry path, modeled as digital buffers/series resistance only.
gate('U31',[3],4,all)
for ref in ['R35','R55']:
    gates.append(([net(ref,1)],net(ref,2),all))

def comb(inp,master=True,armed=True):
    d={'GND':False,'+3.3V':True,'+5V':True,'HW_PERMIT':master,'ARMED':armed,**inp}
    for _ in range(18):
        for ins,out,op in gates:
            if all(n in d for n in ins):d[out]=bool(op([d[n] for n in ins]))
    return d
healthy={'PWR5_OK':True,'REF_OK':True,'WD_OK':True,'HW_WD_OK':True,'HW_SUPPLY_OK':True,
         'HW_SHORT_OK':True,'HW_LONG_OK':True,'HW_CAL_OK':True,'CONFIG_VALID':True,
         'DAC_CS_N':True,'DAC2_CS_N':True,'DAC_LDAC_N':True,'Out':False,'TXgateIn':False,
         'HW_RF_PRESENT':False,'HW_TRAIN_HOLD':False,'HW_PULSE_TRIP':False,'HW_TRAIN_TRIP':False,
         'HW_J1_POS':False,'HW_J1_NEG':False,'HW_J2_POS':False,'HW_J2_NEG':False,
         net('U13',7):False,net('U13',6):False,'OV2_POS':False,'OV2_NEG':False}
o=comb(healthy,False,False)
assert o['HW_CLEAR_N'] and o['HW_MASTER_D'] and not o['TOMCO_GATE_DRV']
faults=['PWR5_OK','REF_OK','WD_OK','HW_WD_OK','HW_SUPPLY_OK','HW_SHORT_OK','HW_LONG_OK','HW_CAL_OK',
        'HW_PULSE_TRIP','HW_TRAIN_TRIP','HW_J1_POS','HW_J1_NEG','HW_J2_POS','HW_J2_NEG',
        net('U13',7),net('U13',6),'OV2_POS','OV2_NEG']
checks=0
# All combinations of hardware fail inputs must inhibit the master latch.
for bits in itertools.product([False,True],repeat=14):
    inp=dict(healthy)
    for key,b in zip(faults[:14],bits):inp[key]=healthy[key]^b
    o=comb(inp)
    assert o['HW_CLEAR_N']==(not any(bits)),(bits,o)
    q=o['HW_CLEAR_N']
    if not q:
        restored=comb(healthy,q,False)
        assert not restored['TOMCO_GATE_DRV'] and not restored['HW_RUN_OK']
    checks+=1
for fault in faults:
    inp={**healthy,fault:not healthy[fault],'Out':True,'TXgateIn':True}
    o=comb(inp);assert not o['HW_CLEAR_N']
    o=comb(inp,False,False);assert not o['TOMCO_GATE_DRV']
    # Any GPIO ARM toggling after the fault cannot remove physical inhibition.
    for arm in [False,True,False,True]:assert not comb(healthy,False,arm)['TOMCO_GATE_DRV']
    checks+=1
assert not comb({**healthy,'Out':True})['HW_MASTER_D']
assert not comb({**healthy,'HW_RF_PRESENT':True})['HW_MASTER_D']
assert comb({**healthy,'Out':True,'TXgateIn':True})['TOMCO_GATE_DRV']
def step(inp,q,old_ack,ack):
    o=comb(inp,q,True)
    if not o['HW_CLEAR_N']:q=False
    elif ack and not old_ack:q=o['HW_MASTER_D']
    return q,ack
q,ack=step(healthy,False,False,False)
q,ack=step(healthy,q,ack,True);assert q
q,ack=step({**healthy,'HW_WD_OK':False},q,ack,True);assert not q
q,ack=step(healthy,q,ack,True);assert not q # held ACK cannot restart
q,ack=step(healthy,q,ack,False)
q,ack=step({**healthy,'Out':True},q,ack,True);assert not q # busy ACK rejected
q,ack=step(healthy,q,ack,False)
q,ack=step(healthy,q,ack,True);assert q # physical release/repress, healthy & idle
for fault in ['CONFIG_VALID','DAC_CS_N','DAC2_CS_N','DAC_LDAC_N']:
    o=comb({**healthy,fault:False,'Out':True,'TXgateIn':True})
    assert not o['CLEAR_N']
    assert not comb({**healthy,fault:False},True,False)['TOMCO_GATE_DRV']

def resistance(ref):
    v=new[ref].findtext('value');return float(v.rstrip('kM'))*({'k':1e3,'M':1e6}.get(v[-1],1))
def rset(ref):
    rs=[r for r,p in members[net(ref,3)] if r.startswith('R')]
    assert len(rs)==1
    return resistance(rs[0])
timers={}
for ref,ndiv in [('U46',1),('U48',512),('U49',4096),('U50',262144),('U56',4096)]:
    timers[ref]=ndiv*rset(ref)/50000*1e-6
assert .57e-3<timers['U48']<.62e-3
assert .54<timers['U50']<.56
assert 9e-6<timers['U46']<11e-6
assert .019<timers['U56']<.021
# Event-driven nominal RC recurrence, including the detector hold after each
# requested 500us pulse. At 1kHz this makes a counted 510us per millisecond.
def rc_profile(tau):
    v=0;peak=0;period=.001;on=.0005+timers['U46']
    for train in range(80):
        for pulse in range(500):
            v=3.3+(v-3.3)*math.exp(-on/tau);peak=max(peak,v)
            v*=math.exp(-(period-on)/tau)
        v*=math.exp(-4.5/tau)
    return peak
short=rc_profile(1);long=rc_profile(4.7)
assert short<2.5*3010/9990 and long<2.5*10000/83200
# A stuck-on output trips both budgets even if the pulse timer were absent.
assert -math.log(1-(2.5*3010/9990)/3.3)<.3
assert -4.7*math.log(1-(2.5*10000/83200)/3.3)<.5
def violations(path):
    x=json.loads(Path(path).read_text())
    return {(s['uuid_path'],v['type'],v['severity'],tuple(i['uuid'] for i in v['items'])) for s in x['sheets'] for v in s['violations']}
assert violations('tmp/autonomy_before_erc.json')==violations('tmp/autonomy_after_erc.json')
print(f'PASS: {len(old)} existing parts preserved; {len(new)-len(old)} added; {checks} hardware fault combinations/sequences; unchanged 2 baseline ERC errors.')
print('Nominal timer seconds:',timers)
print('Nominal RC peaks, 500us / 1kHz / 500ms every5s:',round(short,6),round(long,6),'V')
print('Limits: no analog tolerance/RF/cutoff measurement, no PCB routing or exposure qualification.')
