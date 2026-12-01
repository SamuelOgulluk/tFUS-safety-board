"""Schematic-only review. Linear/sampling models are not device qualification.

Run with a freshly exported XML netlist. This script never opens the PCB and
never writes schematic or firmware sources.
"""
from pathlib import Path
import csv, hashlib, itertools, json, math, re, sys, xml.etree.ElementTree as ET
import numpy as np

BASE=Path(__file__).resolve().parents[2]
SOURCE=BASE/(sys.argv[1] if len(sys.argv)>1 else 'tmp/revue_schema_20261026.xml')
doc=ET.parse(SOURCE).getroot()
parts={c.get('ref'):c for c in doc.findall('./components/comp')}
nets={n.get('name').split('/')[-1]:{(p.get('ref'),p.get('pin')) for p in n.findall('node')} for n in doc.findall('./nets/net')}
pn={p:n for n,ps in nets.items() for p in ps}
selection=json.loads((BASE/'output/budget/selection_achat.json').read_text(encoding='utf8'))
rows={r['Reference']:r for r in csv.DictReader((BASE/'documentation/bom_schematic_live.csv').open(encoding='utf8'))}
def value(ref):
    m=re.match(r'([0-9.]+)\s*([pnukM]?)',parts[ref].findtext('value'))
    return float(m[1])*{'':1,'p':1e-12,'n':1e-9,'u':1e-6,'k':1e3,'M':1e6}[m[2]]
def net(ref,pin):return pn[ref,str(pin)]
def par(*rs):return 1/sum(1/r for r in rs)
def natural(ref):return re.sub(r'\d+',lambda m:m[0].zfill(5),ref)
def expm(a,t):
    eigen,v=np.linalg.eig(a)
    return np.real_if_close(v@np.diag(np.exp(-eigen*t))@np.linalg.inv(v)).real
def cap(ref,a,b):assert {net(ref,1),net(ref,2)}=={a,b},(ref,a,b)
def rc_record(name,ref,r,internal_c=0):
    c=value(ref)+internal_c;tau=r*c
    return dict(name=name,ref=ref,C_F=c,R_ohm=r,tau_s=tau,fc_Hz=1/(2*math.pi*tau),kind='nominal linear pole; not complete sensor dynamics')

categories={}
def classify(name,refs):
    for ref in refs:
        assert ref in parts and ref not in categories,ref
        categories[ref]=name
classify('RMS output amplitude filter',['C3','C4'])
classify('RMS RF coupling',['C18','C20'])
classify('ADL reference FLT1',['C19','C21'])
classify('ADL envelope-only FLT2',['C25','C26'])
classify('ADL envelope-only FLT3',['C24','C27'])
classify('ADL RMS FLT4',['C22','C23'])
classify('Fast RF coupling',['C40','C81'])
classify('Shared RF bias bypass',['C41','C42'])
classify('Instantaneous threshold local bypass',['C47','C48','C91','C92'])
classify('RF presence threshold bypass',['C49','C50'])
classify('MCU threshold readback reservoir',['C93','C94','C124','C125'])
classify('Supervisor SENSE filtering',['C51','C103','C106'])
classify('Supervisor release delay CT',['C52','C105','C108'])
classify('Physical ACK debounce',['C126'])
classify('Slow RMS averaging CAVE',['C128'])
classify('External ADC RMS acquisition reservoir',['C66','C67'])
classify('External ADC threshold reservoir',['C68','C69','C70','C71'])
classify('External ADC supply reservoir',['C72','C73'])
rails={'+12V','+5V','+3.3V','GND'}
refs={'HW_REF2V5','VREF_2V5','ADC_REF_3V'}
for ref in sorted(parts,key=natural):
    if not ref.startswith('C') or ref in categories:continue
    ends={net(ref,1),net(ref,2)}
    if ends<=rails:classify('Supply decoupling',[ref])
    elif 'GND' in ends and ends&refs:classify('Reference bypass',[ref])
    else:raise AssertionError(('Unclassified capacitor',ref,ends))
assert len(categories)==sum(r.startswith('C') for r in parts)
inventory=[dict(ref=r,value=parts[r].findtext('value'),category=categories[r],nets=[net(r,1),net(r,2)],specified_tolerance=rows[r]['Tolerance'],proposed_MPN=selection[r]['mpn']) for r in sorted(categories,key=natural)]
for r,u,p in [('C19','U8',3),('C21','U9',3),('C22','U8',14),('C23','U9',14),('C24','U8',1),('C27','U9',1),('C25','U9',16),('C26','U8',16)]:
    cap(r,net(u,p),'GND' if p==3 else '+5V')

poles=[rc_record('FLT1','C19',10000,5e-12),rc_record('FLT2','C26',400,.4e-12),rc_record('FLT3','C24',250,.8e-12),rc_record('FLT4','C22',400,20e-12),
       rc_record('Analog1/2 nominal sourcing model','C3',par(value('R1')+100,value('R8'))),rc_record('ADC CH0/1 ideal buffer','C66',value('R40')),
       rc_record('ADC CH6/7 ideal buffer','C72',value('R46')),
       rc_record('Presence HI','C49',par(value('R76'),value('R77'))),rc_record('RF bias','C41',par(value('R13'),value('R14')))]
poles[-1].update(C_F=value('C41')+value('C42'),tau_s=par(value('R13'),value('R14'))*(value('C41')+value('C42')))
poles[-1]['fc_Hz']=1/(2*math.pi*poles[-1]['tau_s'])
for r,top,bottom,c in [('U18','R19','R20','C51'),('U44','R83','R84','C103'),('U45','R85','R86','C106')]:
    poles.append(rc_record(r+' SENSE',c,par(value(top),value(bottom))))
cap('C3','Analog1','GND');cap('C4','Analog2','GND')
for ref,adc in [('C66',0),('C67',1),('C68',2),('C69',3),('C70',4),('C71',5),('C72',6),('C73',7)]:cap(ref,f'ADC_CH{adc}','GND')

# Full loaded, three-node threshold network. The MCU reservoir pole is not the
# same as the comparator node's settling time; solve each observed node.
thresholds=[]
for name,rd,rr,rg,ra,ro,c0,ca,co in [
 ('J1_HI','R15','R109','R110','R42','R120','C47','C68','C124'),
 ('J1_LO','R16','R111','R112','R43','R121','C48','C69','C125'),
 ('J2_HI','R17','R114','R115','R44','R66','C91','C70','C93'),
 ('J2_LO','R18','R116','R117','R45','R67','C92','C71','C94')]:
    n=net(rd,2)
    assert net(rr,2)==net(rg,1)==net(ra,1)==net(ro,1)==n
    cap(c0,n,'GND');cap(ca,net(ra,2),'GND');cap(co,net(ro,2),'GND')
    rt=par(value(rd),value(rr),value(rg));a=value(ra);o=value(ro)
    g=np.array([[1/rt+1/a+1/o,-1/a,-1/o],[-1/a,1/a,0],[-1/o,0,1/o]])
    cc=np.array([value(c0),value(ca),value(co)])
    matrix=np.diag(1/cc)@g
    evals=np.linalg.eigvals(matrix).real
    def settle(j):
        lo,hi=0,0.1
        for _ in range(60):
            mid=(lo+hi)/2
            err=(expm(matrix,mid)@np.ones(3))[j]
            if err>1/8192:lo=mid
            else:hi=mid
        return hi
    thresholds.append(dict(name=name,local_cap=c0,offset_V=2.5*rt/value(rr),dac_gain=rt/value(rd),
       pole_taus_s=sorted((1/evals).tolist()),normalized_step_half_12bit_settling_s={node:settle(j) for j,node in enumerate(['comparator','external_ADC','MCU'])}))
assert thresholds[0]['offset_V']==thresholds[2]['offset_V']

# AC analysis, two fast RF branches with the actual common bias capacitor.
# Each RF connector is an ideal imposed terminal voltage; this is not a model
# of the unselected coupler or of the OPA810 closed-loop response.
fast_nodes=[net('C40',2),'RF_SENSE_BIASED',net('C81',2),'RF2_SENSE_BIASED','VBIAS_RF']
def fast_transfer(f,cin):
    y=np.zeros((5,5),complex);b=np.zeros(5,complex);s=2j*math.pi*f
    def elem(i,j,v):
        y[i,i]+=v
        if j is not None:y[j,j]+=v;y[i,j]-=v;y[j,i]-=v
    elem(0,1,1/value('R11'));elem(1,4,1/value('R12'))
    elem(2,3,1/value('R60'));elem(3,4,1/value('R61'))
    elem(4,None,1/value('R13')+1/value('R14')+s*(value('C41')+value('C42')))
    elem(1,None,s*cin);elem(3,None,s*cin)
    elem(0,None,s*value('C40'));b[0]+=s*value('C40')
    elem(2,None,s*value('C81'))
    x=np.linalg.solve(y,b)
    return dict(f_Hz=f,Cin_F=cin,gain=abs(x[1]),relative_to_half=abs(x[1])/.5,phase_deg=float(np.angle(x[1],deg=True)),cross_channel_relative_dB=20*math.log10(abs(x[3]/x[1])))
fast=[fast_transfer(f,c) for c in [2.5e-12,12.5e-12,52.5e-12] for f in [200e3,500e3,800e3,2e6]]

# External ADC sample-capacitor charge sharing: two-node linear network.
# Cpin=7pF, Csample=20pF, Rsw=1k typical from Microchip Fig.4-1.
# Worst illustrative initial difference is 3V; reservoir starts at target.
def sample_error(rs,cres,fclk,rsw=1000,cs=20e-12):
    cr=cres+7e-12
    mat=np.array([[(1/rs+1/rsw)/cr,-1/(rsw*cr)],[-1/(rsw*cs),1/(rsw*cs)]])
    initial=np.array([0.,3.])
    result=expm(mat,1.5/fclk)@initial
    return dict(Rsource_ohm=rs,Creservoir_F=cres,fclock_Hz=fclk,acquisition_s=1.5/fclk,
                remaining_sample_error_V=abs(result[1]),error_LSB_at_3V=abs(result[1])/(3/4096))
sampling=[sample_error(rs,c,f) for rs,c in [(value('R40'),value('C66')),(100,value('C66')),(1000,100e-9)] for f in [1e6,656250,250e3,100e3]]
assert sample_error(1000,1e-9,100e3)['error_LSB_at_3V']<.5

# Exact energy retention of an isolated rectangular amplitude pulse after two
# external RC filters, with all output tails included and an ideal buffer.
# This deliberately does NOT model the ADL RMS core as a linear voltage RC.
t1=poles[4]['tau_s'];t2=value('R40')*value('C66')
def energy_retention(t,a=t1,b=t2):
    loss=(a**3*(-math.expm1(-t/a))-b**3*(-math.expm1(-t/b)))/(a*a-b*b)
    return 1-loss/t
energy=[dict(pulse_s=t,retained=energy_retention(t),lost_pct=100*(1-energy_retention(t))) for t in [20e-6,50e-6,100e-6,200e-6,500e-6,1e-3]]
assert 0<energy_retention(100e-6)<1
assert energy_retention(500e-6)>energy_retention(100e-6)
tt=np.linspace(0,100e-6+30*max(t1,t2),100000)
step=lambda t:np.where(t>=0,1-(t1*np.exp(-np.maximum(t,0)/t1)-t2*np.exp(-np.maximum(t,0)/t2))/(t1-t2),0)
yy=step(tt)-step(tt-100e-6)
numeric=np.trapezoid(yy*yy,tt)/100e-6
assert abs(numeric-energy_retention(100e-6))<1e-7

# Component tolerance only, not internal R, DC bias, temperature or aging.
tol_examples={}
for name,r,c,rt,ct in [('Analog output',par(10100,20000),value('C3'),.001,.05),('ADC RMS',value('R40'),value('C66'),.01,.05),('Fast coupling',value('R11')+value('R12'),value('C40'),.001,.10)]:
    tol_examples[name]=dict(tau_min_s=r*(1-rt)*c*(1-ct),tau_max_s=r*(1+rt)*c*(1+ct),excludes='sensor impedance variation, capacitor bias/temperature/aging, parasitics')
supervision=[]
for name,rt,rb in [('5V','R19','R20'),('3V3','R83','R84'),('HW_REF','R85','R86')]:
    vs=[v*(1+value(rt)*a/(value(rb)*b))+i*value(rt)*a for v,a,b,i in itertools.product([.405*.98,.405*1.02],[.995,1.005],[.995,1.005],[-25e-9,25e-9])]
    supervision.append(dict(name=name,nominal_V=.405*(1+value(rt)/value(rb)),engineering_min_V=min(vs),engineering_max_V=max(vs)))
timing=dict(ACK_press_RC_s=value('R124')*value('C126'),ACK_release_RC_s=(value('R124')+value('R105'))*value('C126'),
            CT_formula_note='TPS3808 typical data-sheet C_T=(t_D-0.5ms)*175 nF/s')
# Manufacturer equation: C_T = (t_D - 0.5 ms) * 175 nF/s.
timing['CT_nominal_release_s']={r:value(c)/175e-9+.0005 for r,c in [('U18','C52'),('U44','C105'),('U45','C108')]}

# LTC1966 uses a sampled input: do not interpret its 8Mohm time-averaged
# impedance as a DC gain divider for the converted samples (data sheet p26).
ltc_rth=par(value('R128'),value('R129'))
ltc=dict(divider_from_RAW=value('R129')/(value('R128')+value('R129')),
         source_Rth_ohm=ltc_rth,acquisition_typical_s=2.5e-6,Csample_typical_F=2.5e-12,
         internal_switch_typical_ohm=6000,
         simple_sample_tau_s=(ltc_rth+6000)*2.5e-12,
         eight_Mohm_gain_divider_not_valid=True,
         power_tau_ideal_s=85e3*value('C128'),
         power_tau_RC_corners_s=[75e3*.9*value('C128'),95e3*1.1*value('C128')],
         crest_factor_rectangular={str(d):1/math.sqrt(d) for d in [.5,.1,.0625,.01,.001]},
         condition='Implicit mean-square model only valid outside clipping; no guarantee at startup or high CF')

srcfiles=[BASE/'hardware/board_safety'/s.findtext('title_block/source') for s in doc.findall('./design/sheet')]
assert len(srcfiles)==6 and all(p.exists() for p in srcfiles)
hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in srcfiles}
result=dict(date='2026-10-26',scope='Six active schematic sheets only; PCB excluded; no physical tests',
            source_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),schematic_sha256=hashes,
            parts=len(parts),capacitors=len(inventory),capacitor_inventory=inventory,nominal_poles=poles,
            loaded_thresholds=thresholds,fast_RF_ac=fast,ADC_sampling_examples=sampling,
            post_RMS_external_filter_energy=energy,passive_tolerance_examples=tol_examples,
            supply_supervision=supervision,timing=timing,LTC1966=ltc,
            no_proof_claims=['No acoustic exposure limit established','No guaranteed detector pulse-energy accuracy','No complete fault-tolerance qualification','No PCB or firmware validation'])
out=BASE/'documentation/revue_schematics_20261026_calculs.json'
out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
with (BASE/'documentation/revue_schematics_20261026_condensateurs.csv').open('w',newline='',encoding='utf-8-sig') as f:
    writer=csv.DictWriter(f,fieldnames=list(inventory[0]),delimiter=';');writer.writeheader();writer.writerows(inventory)
print(json.dumps({k:result[k] for k in ['parts','capacitors','loaded_thresholds','ADC_sampling_examples','post_RMS_external_filter_energy','timing']},indent=2))
