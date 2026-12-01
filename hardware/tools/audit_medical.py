"""Recalculate from a fresh exported netlist; never certifies hardware safety.

Run after KiCad export: python hardware/tools/audit_medical.py tmp/audit_medical_after.xml
The assumptions below are explicitly separated from guaranteed data-sheet limits.
"""
from pathlib import Path
import sys, json, math, hashlib, itertools, re, xml.etree.ElementTree as E
import numpy as np
from kicad_edit import parse, kids, get, prop

B = Path(__file__).resolve().parents[2]
source = B / (sys.argv[1] if len(sys.argv) > 1 else 'tmp/audit_medical_after.xml')
root = E.parse(source).getroot()
cs = {c.get('ref'): c for c in root.findall('./components/comp')}
nodes = {n.get('name').split('/')[-1]: {(p.get('ref'), p.get('pin')) for p in n.findall('node')} for n in root.findall('./nets/net')}
pn = {p:n for n,ps in nodes.items() for p in ps}
def net(r,p): return pn[r,str(p)]
def val(r):
    m = re.match(r'([0-9.]+)\s*([pnukM]?)', cs[r].findtext('value'))
    return float(m[1])*{'':1,'p':1e-12,'n':1e-9,'u':1e-6,'k':1e3,'M':1e6}[m[2]]
def par(*rs): return 1/sum(1/r for r in rs)
def expect(r, ps):
    for p,n in ps.items(): assert net(r,p)==n,(r,p,net(r,p),n)

# Manufacturer pin tables, including the unusual TLV3502 SOIC pin order.
checked = {
 'U8':{4:'+5V',15:'+5V',5:'GND',17:'GND',11:'VRMS_J1_RAW'},
 'U9':{4:'+5V',15:'+5V',5:'GND',17:'GND'},
 'U13':{1:'RF_CMP',2:'V_OV_HI',3:'V_OV_LO',4:'RF_CMP',5:'GND',8:'+3.3V'},
 'U33':{1:'RF2_CMP',2:'V_OV2_HI',3:'V_OV2_LO',4:'RF2_CMP',5:'GND',8:'+3.3V'},
 'U17':{1:'VREF_2V5',2:'DAC_J1_HI',3:'DAC_J1_LO',4:'DAC_J2_HI',5:'DAC_J2_LO',6:'GND',7:'+5V',8:'+3.3V',9:'GND',10:'+3.3V',11:'DAC_LDAC_N',12:'DAC_CS_N',13:'SPI2_SCK',14:'SPI2_MOSI',15:'SPI2_MISO',16:'+3.3V',17:'GND'},
 'U38':{1:'+5V',2:'HW_REF2V5',3:'GND'},
 'U43':{1:'+3.3V',10:'+3.3V',3:'+3.3V',6:'+3.3V',5:'GND',7:'WD',8:'WD_OK',11:'GND'},
 'U59':{1:'GND',2:'AVG_J1_IN',3:'GND',4:'GND',5:'AVG_J1_RMS',6:'GND',7:'+3.3V',8:'GND'},
 'U60':{1:'+3.3V',2:'DAC_AVG_CS_N',3:'SPI2_SCK',4:'SPI2_MOSI',5:'GND',6:'HW_REF2V5',7:'GND',8:'DAC_AVG_RAW'},
 'U51':{1:'HW_AVG_OK',2:'AVG_J1_RMS',3:'AVG_J1_LIMIT',4:'GND',5:'AVG_J1_IN',6:'AVG_RANGE_LIMIT',7:'HW_AVG_RANGE_TRIP',8:'+3.3V'},
 'U58':{1:'HW_ACK',2:'GND',3:'HW_MASTER_D',4:'HW_PERMIT',5:'+3.3V',6:'HW_CLEAR_N'},
 'U25':{1:'Reset',2:'GND',3:'+3.3V',4:'ARMED',5:'+3.3V',6:'CLEAR_N'},
 'U27':{1:'TXgateIn',2:'Blanking',3:'GND',4:'TOMCO_GATE_DRV',5:'+5V'},
 'U31':{2:'GND',4:'HW_GATE_ACTUAL',5:'+3.3V'},
 'U4':{'A1':'+5V','A2':'SSR_RETURN',11:'TOMCO_AUX5',14:'TOMCO_SHUTDOWN_N'},
}
for r,ps in checked.items(): expect(r,ps)
before=E.parse(B/'tmp/audit_medical_current.xml').getroot()
oldcs={c.get('ref'):c for c in before.findall('./components/comp')}
assert oldcs.keys()==cs.keys()
def partitions(doc):
    return {frozenset((p.get('ref'),p.get('pin')) for p in n.findall('node')) for n in doc.findall('./nets/net')}
assert partitions(before)==partitions(root),'Unexpected electrical connection change'
for r,c in cs.items():
    for field in ['value','footprint','tstamps']:
        if (r in ['R56','R57'] and field=='value') or (r in ['C32','C33','C34'] and field=='footprint'):continue
        assert c.findtext(field)==oldcs[r].findtext(field),(r,field)
assert nodes['AVG_J1_RMS']=={('U59','5'),('C128','1'),('U51','2')}
assert nodes['HW_GATE_ACTUAL']=={('U31','4'),('R57','1'),('U47','2')}

fpissues=[]
for r,c in cs.items():
    lib,name=c.findtext('footprint').split(':')
    f=Path('C:/Program Files/KiCad/10.0/share/kicad/footprints')/(lib+'.pretty')/(name+'.kicad_mod')
    pads={str(x[1]) for x in kids(parse(f.read_text(encoding='utf8')),'pad') if x[1]}
    pins={p for rr,p in pn if rr==r}
    missing=sorted(pins-pads)
    if missing or (r.startswith(('C','R')) and len(pads)!=2) or (r.startswith('J') and 'Package_' in lib):
        fpissues.append(dict(ref=r,footprint=c.findtext('footprint'),missing_pads=missing,kind='pin_count_or_component_family'))

# Nominal RF thresholds; programmable range at reset differs from maximum configuration.
rf={}
for label,rd,rr,rg in [('HI','R15','R109','R110'),('LO','R16','R111','R112')]:
    z=par(val(rd),val(rr),val(rg));a=z/val(rr)*2.5;b=z/val(rd)
    # Include both ADC reservoir and MCU readback branches for transient poles.
    ro=val('R120' if label=='HI' else 'R121')
    ra=val('R42' if label=='HI' else 'R43')
    cap=[val('C47' if label=='HI' else 'C48'),val('C68' if label=='HI' else 'C69'),val('C124' if label=='HI' else 'C125')]
    g=np.array([[1/z+1/ra+1/ro,-1/ra,-1/ro],[-1/ra,1/ra,0],[-1/ro,0,1/ro]])
    taus=sorted((1/np.linalg.eigvals(np.diag(1/np.array(cap))@g)).real.tolist())
    rf[label]=dict(offset_V=a,DAC_coefficient=b,Rth_ohm=z,reset_2V5_fullscale_V=[a,a+b*2.5*(65535/65536)],configured_5V_fullscale_V=[a,a+b*5*(65535/65536)],three_pole_taus_s=taus,conservative_12bit_step_settling_s=math.log(8192)*max(taus))
rf_corners={}
for name,refs in [('J1_HI',['R15','R109','R110','R120']),('J1_LO',['R16','R111','R112','R121']),('J2_HI',['R17','R114','R115','R66']),('J2_LO',['R18','R116','R117','R67'])]:
    vals=[]
    for ts in itertools.product([.995,1.005],repeat=4):
        gd,gr,gg,go=[1/(val(r)*t) for r,t in zip(refs,ts)]
        for vr,vd,vm,i in itertools.product([2.4625,2.5375],[-.3,5.8,None],[-.3,3.6],[-2e-6,2e-6]):
            vals.append((gr*vr+(gd*vd if vd is not None else 0)+go*vm+i)/(gr+gg+go+(gd if vd is not None else 0)))
    rf_corners[name]=dict(min_V=min(vals),max_V=max(vals),corners=len(vals),assumptions='R +/-0.5%, REF +/-1.5%, DAC -0.3..5.8V or floating, MCU -0.3..3.6V through readback R, aggregate injection +/-2uA; excludes component failure and comparator errors')

uv={}
for rail,rt,rb in [('5V','R19','R20'),('3V3','R83','R84'),('2V5','R85','R86')]:
    t,b=val(rt),val(rb)
    # Guaranteed TPS3808G01 ±2%; resistor bounds here are an explicit engineering envelope.
    corners=[v*(1+t*x/(b*y))+i*t*x for v,x,y,i in itertools.product([.405*.98,.405*1.02],[.995,1.005],[.995,1.005],[-25e-9,25e-9])]
    uv[rail]=dict(nominal_V=.405*(1+t/b),min_V=min(corners),max_V=max(corners),sense_Rth_ohm=par(t,b),sense_tau_s=par(t,b)*1e-9,assumption='resistors +/-0.5% effective; SENSE +/-25nA; full-temperature threshold +/-2%')

avgz=par(val('R133'),val('R134'),val('R135'))
avg_offset=2.5*avgz/val('R134');avg_coeff=avgz/val('R133')
avg_corners=[]
for ts in itertools.product([.995,1.005],repeat=3):
    d,rr,g=[val(r)*t for r,t in zip(['R133','R134','R135'],ts)]
    for vref,vd in itertools.product([2.4625,2.5375],[-.3,3.6,None]):
        gd=0 if vd is None else 1/d
        avg_corners.append((gd*(vd or 0)+vref/rr)/(gd+1/rr+1/g))
mean=dict(attenuation_from_RAW_unloaded=val('R129')/(val('R128')+val('R129')),
          attenuation_from_RAW_with_typical_8Mohm_input=par(val('R129'),8e6)/(val('R128')+par(val('R129'),8e6)),
          limit_offset_V=avg_offset,DAC_coefficient=avg_coeff,
          limit_at_DAC_2V5_V=avg_offset+avg_coeff*2.5*(4095/4096),
          gain2_rail_limited_3V3_hypothesis_V=avg_offset+avg_coeff*3.3,
          passive_fault_envelope_limit_max_V=max(avg_corners),
          comparator_trip_allowance_at_25C_V=.010+.005/2,
          cave_uF=val('C128')*1e6,
          ideal_power_tau_s=85e3*val('C128'),
          ideal_tau_RC_corners_s=[75e3*val('C128')*.9,95e3*val('C128')*1.1],
          cave_leakage_gain_30Mohm=30e6/(30e6+85e3),
          range_threshold_V=2.5*val('R131')/(val('R130')+val('R131')),
          qualification='NO dynamic safety guarantee: CF, startup, offsets, temperature, capacitor leakage and calibration remain open')
mean['gain2_saturation_not_a_precision_setpoint']=True
mean['ideal_10s_power_step_fraction']=1-math.exp(-10/mean['ideal_power_tau_s'])
mean['ideal_10s_voltage_step_fraction']=math.sqrt(mean['ideal_10s_power_step_fraction'])
mean['rectangular_envelope_crest_factor']={str(d):1/math.sqrt(d) for d in [.5,.1,.0625,.01,.001]}
mean['ideal_trip_time_at_power_ratio_s']={str(k):-mean['ideal_power_tau_s']*math.log(1-1/k) for k in [1.01,1.1,2,4,10]}

# Independent Boolean reconstruction from the exported pin nets, no historical manifest.
gates=[]
def gate(r,ps,op,f):gates.append(([net(r,p) for p in ps],net(r,op),f))
for r in ['U3','U26','U27']:gate(r,[1,2],4,all)
for r in ['U15','U16','U34','U35']:gate(r,[1,2],4,any)
for r in ['U22','U23','U24']:gate(r,[1,3,6],4,all)
gate('U21',[2],4,lambda x:not x[0])
for ps,op in [([1,2],3),([4,5],6),([9,10],8)]:gate('U47',ps,op,any)
for ps,op in [([1,2,13],12),([3,4,5],6),([9,10,11],8)]:gate('U54',ps,op,all)
for ip,op in [(3,4),(5,6),(9,8)]:gate('U53',[ip],op,lambda x:not x[0])
gate('U31',[3],4,all)
for r in ['R35','R55']:gates.append(([net(r,1)],net(r,2),all))
def comb(ins,q=True,arm=True):
    d={'GND':False,'+3.3V':True,'+5V':True,'HW_PERMIT':q,'ARMED':arm,**ins}
    for _ in range(14):
        for ps,op,f in gates:
            if all(p in d for p in ps):d[op]=bool(f([d[p] for p in ps]))
    return d
ok={n:True for n in ['PWR5_OK','HW_SUPPLY_OK','WD_OK','HW_AVG_OK','HW_CAL_OK','CONFIG_VALID','DAC_CS_N','DAC_AVG_CS_N','DAC_LDAC_N']}
ok.update({'HW_AVG_RANGE_TRIP':False,'RF_PRESENT':False,'Out':False,'TXgateIn':False,'HW_ACK_RC':False})
compouts=[net(r,p) for r in ['U13','U33'] for p in [7,6]]
ok.update({n:False for n in compouts+[net('U14',7),net('U14',6)]})
faults=['PWR5_OK','HW_SUPPLY_OK','WD_OK','HW_AVG_OK','HW_CAL_OK','HW_AVG_RANGE_TRIP']+compouts
cases=0
for bits in itertools.product([False,True],repeat=len(faults)):
    inp={**ok,'Out':True,'TXgateIn':True}
    inp.update({n:ok[n]^b for n,b in zip(faults,bits)})
    d=comb(inp)
    assert d['HW_CLEAR_N']==(not any(bits))
    if any(bits):assert not comb(inp,False,False)['TOMCO_GATE_DRV']
    cases+=1
for busy in ['Out','RF_PRESENT']:
    assert not comb({**ok,busy:True},False,False)['HW_MASTER_D']
assert comb(ok,False,False)['HW_MASTER_D']
assert comb({**ok,'Out':True,'TXgateIn':True})['TOMCO_GATE_DRV']
for config in ['CONFIG_VALID','DAC_CS_N','DAC_AVG_CS_N','DAC_LDAC_N']:
    assert not comb({**ok,config:False})['CLEAR_N']

def step(ins,q,a,old_ack,old_arm,ack,arm):
    d=comb(ins,q,a)
    if not d['HW_CLEAR_N']:q=False
    elif ack and not old_ack:q=d['HW_MASTER_D']
    d=comb(ins,q,a)
    if not d['CLEAR_N']:a=False
    elif arm and not old_arm:a=True
    return q,a,ack,arm
for fault in faults:
    q,a,ac,ar=step(ok,False,False,False,False,True,False)
    assert q and not a
    q,a,ac,ar=step(ok,q,a,ac,ar,True,True)
    assert q and a
    bad={**ok,fault:not ok[fault],'Out':True,'TXgateIn':True}
    q,a,ac,ar=step(bad,q,a,ac,ar,True,True)
    assert not q and not a
    for arm in [False,True,False,True]:
        q,a,ac,ar=step(ok,q,a,ac,ar,True,arm)
        assert not q and not a,'Held ACK must not rearm'
    q,a,ac,ar=step(ok,q,a,ac,ar,False,False)
    q,a,ac,ar=step(ok,q,a,ac,ar,True,False)
    assert q and not a
    q,a,ac,ar=step(ok,q,a,ac,ar,True,True)
    assert q and a

pcbpath=B/'hardware/board_safety/board_safety.kicad_pcb'
pcb=parse(pcbpath.read_text(encoding='utf8'))
pcbr={str(prop(f,'Reference')[2]):str(f[1]) for f in kids(pcb,'footprint')}
sources={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (B/'hardware/board_safety').glob('*.kicad_sch') if p.name!='support_nucleo.kicad_sch'}
report=dict(status='NOT_VALIDATED_FOR_MEDICAL_USE',source=str(source.relative_to(B)),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),schematic_sha256=sources,
            component_count=len(cs),checked_pin_tables=list(checked),remaining_footprint_issues=fpissues,
            rf_nominal=rf,rf_passive_corners=rf_corners,supervisor=uv,mean=mean,
            ADL_filter_nominal=[dict(name=name,Rinternal_typical_ohm=r,Ctotal_F=c,tau_s=r*c,fc_Hz=1/(2*math.pi*r*c)) for name,r,c in [('FLT1',10000,val('C19')+5e-12),('FLT2',400,val('C25')+.4e-12),('FLT3',250,val('C24')+.8e-12),('FLT4',400,val('C22')+20e-12)]],
            coupler_examples_not_selected=[dict(line_W=p,coupling_dB=c,sample_W=p*10**(-c/10),sample_dBm=10*math.log10(p*1000)-c,ADL_absmax_margin_dB=19-(10*math.log10(p*1000)-c)) for p,c in itertools.product([100,120],[30,40])],
            rms_divider_nominal=val('R8')/(val('R1')+val('R8')),
            rms_divider_tau_s=par(val('R1')+100,val('R8'))*val('C3'),
            RF_fast_highpass_fc_Hz=1/(2*math.pi*(val('R11')+val('R12'))*val('C40')),
            gate_readbacks=dict(series_ohm=val('R57'),worst_3V6_to_minus_0V3_current_A=3.9/(val('R57')*.99),nominal_high_V=3.3*val('R59')/(val('R57')+val('R59'))),
            watchdog=dict(guaranteed_edge_window_ms=[2.22,9.35],fault_upper_max_ms=12.65,reset_hold_ms=[8.5,11.5]),
            Boolean_fault_combinations=cases,held_ACK_fault_recovery_sequences=len(faults),
            PCB=dict(footprints=len(pcbr),segments=len(kids(pcb,'segment')),vias=len(kids(pcb,'via')),zones=len(kids(pcb,'zone')),missing_current_refs=sorted(cs.keys()-pcbr.keys()),obsolete_refs=sorted(pcbr.keys()-cs.keys())))
target=B/'documentation/audit_medical_20261023_calculs.json'
target.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({k:report[k] for k in ['status','component_count','remaining_footprint_issues','supervisor','mean','gate_readbacks','Boolean_fault_combinations','PCB']},ensure_ascii=True,indent=2))
