"""Reproducible finite stress envelope. Subsystem tests, not a qualification of the full PCB."""
from pathlib import Path
import sys,json,re,xml.etree.ElementTree as E
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'hardware/tools'))
OUT=ROOT/'hardware/simulation/ltspice/stress_20261113';OUT.mkdir(exist_ok=True)
import sim_sequence_blanking_20261112 as H
import sim_robustesse_20261106 as F
xml=E.parse(ROOT/'hardware/simulation/ltspice/carte_actuelle/source_netlist.xml').getroot()
cs={c.get('ref'):c for c in xml.findall('./components/comp')}
def num(ref):
    v=cs[ref].findtext('value').split()[0];m=re.match(r'([\d.]+)(.*)',v)
    return float(m[1])*{'':1,'R':1,'k':1e3,'nF':1e-9,'pF':1e-12,'uF':1e-6}.get(m[2],1)
def table(name,vals):return '.param '+name+'=table(k,'+','.join(f'{i},{v:.12g}' for i,v in enumerate(vals))+')'
def step_params(cases):
    return '\n'.join([f'.step param k 0 {len(cases)-1} 1']+[table(key,[c[key] for c in cases]) for key in cases[0] if isinstance(cases[0][key],(float,int))])
# Current timings; variations explicitly include hypothetical fault cases.
cases=[]
for f in (250e3,517e3,1e6,2e6):
    for phase in (0,.25,.5,.75):
        cases.append(dict(f=f,p=120,phase=phase,cs=num('C182'),ch=num('C184'),cd=num('C198'),c0=2e-9,rl=50,noise=0,stuck=0,delay=75e-9))
for factor in (.8,1.2):
    for c0 in (1e-9,4e-9):
        c=cases[4].copy();c.update(cs=num('C182')*factor,ch=num('C184')/factor,cd=num('C198')*factor,c0=c0);cases.append(c)
for load in (.05,1e9):
    c=cases[4].copy();c['rl']=load;cases.append(c)
for noise in (.1,.5,1,2):
    c=cases[4].copy();c['noise']=noise;cases.append(c)
for delay in (50e-9,90e-9):
    c=cases[4].copy();c['delay']=delay;cases.append(c)
c=cases[4].copy();c['stuck']=1;cases.append(c)
cfg=dict(d5=False,cs='{cs}',ch='{ch}',cd='{cd}')
deck=H.deck('CURRENT BOARD HT stress',cfg,'lente')
deck=re.sub(r'\.param emf=.*', '.param emf=2*sqrt(2*p*50)',deck)
deck=deck.replace('sin(2*pi*{f}*time)','sin(2*pi*{f}*time+2*pi*phase)')
deck=deck.replace('V(env)*{emf}','max(V(env),stuck)*{emf}')
deck=deck.replace('75n','{delay}')
deck=re.sub(r'C0 nl 0 \S+', 'C0 nl 0 {c0}',deck)
# Add optional load fault at transducer-side connector, not fictitious acoustic terminal.
deck=deck.replace('.options plotwinsize=0','RFAULT trx 0 {rl*1e6}\n.options plotwinsize=0')
# Override only fault scenarios: 50 denotes no extra fault load.
deck=deck.replace('RFAULT trx 0 {rl*1e6}','RFAULT trx 0 {if(rl==50,1e12,rl)}')
deck=deck.replace('Vblk blk 0','Vblk cleanblk 0')
deck=deck.replace('* commande serie', 'BNOISE blk 0 V=V(cleanblk)+noise*sin(2*pi*20Meg*time)\n* commande serie')
measure='''
BVDS1 vd1 0 V=abs(V(amp,ssrc))
BVDS2 vd2 0 V=abs(V(trx,ssrc))
BVAMP va 0 V=abs(V(amp))
BVTRX vt 0 V=abs(V(nl))
BG1 gs 0 V=V(g_s,ssrc)
BG2 gh 0 V=V(g_h,hsrc)
BG3 gd 0 V=V(g_d,dsrc)
BOVER ov 0 V=if((V(gs)>3.5)&(V(gh)>3.5),1,0)
BGAP gap 0 V=if((V(gs)<3.5)&(V(gd)<3.5)&(max(V(env),stuck)>.05),1,0)
BPD pd 0 V=I(Rdamp)*I(Rdamp)*4.7
.meas tran vds1 MAX V(vd1)
.meas tran vds2 MAX V(vd2)
.meas tran amp_peak MAX V(va)
.meas tran trx_peak MAX V(vt)
.meas tran vgs_max MAX V(gs)
.meas tran vgs_min MIN V(gs)
.meas tran overlap INTEG V(ov) FROM 29u TO 75u
.meas tran open_rf INTEG V(gap) FROM 29u TO 75u
.meas tran damp_peak MAX V(pd)
.meas tran damp_energy INTEG V(pd) FROM 29u TO 75u
.save V(vd1) V(vd2) V(va) V(vt) V(gs) V(gh) V(gd) V(ov) V(gap) V(pd)
'''
deck=deck.replace('.end\n',step_params(cases)+'\n'+measure+'.end\n')
(OUT/'ht.net').write_text(deck,encoding='ascii');(OUT/'ht_cases.json').write_text(json.dumps(cases,indent=2))
# RF detection: use existing supplier OPA810/comparator model, current passive values.
rf=[]
for g,plim in ((0,100),(0,10),(1,1),(1,.1)):
    for fraction in (.8,.9,.98,1.05):
        th=F.thresholds(plim,g)
        rf.append(dict(g=g,p=plim,frac=fraction,dh=th['vdac_h'],dl=th['vdac_l'],rfnoise=0,refnoise=0,supnoise=0,glitch=0))
for target in ('rfnoise','refnoise','supnoise','glitch'):
    for amp in (.01,.1,.3):
        c=rf[1].copy();c[target]=amp;rf.append(c)
src='(125/75)*.1*sqrt(p)*sqrt(frac)*sin(2*pi*517k*time)'
d=F.deck('RF finite stress envelope',src,100e-6,vdac_h=0,vdac_l=0,tstep='5n')
# Update resistors from the current live KiCad netlist.
for ref in ('R11','R12','R13','R14','R154','R155','R10','R109','R110','R15','R111','R112','R16','R42','R43'):
    d=re.sub(r'(?m)^('+ref+r'\s+\S+\s+\S+)\s+\S+',lambda m:m[1]+' '+str(num(ref)),d)
d=d.replace('VSEL SEL 0 0.0','VSEL SEL 0 {3.3*g}').replace('VDH DAC_HI 0 0','VDH DAC_HI 0 {dh}').replace('VDL DAC_LO 0 0','VDL DAC_LO 0 {dl}')
d=d.replace('VREF ref0 0 2.5','BREF ref0 0 V=2.5+refnoise*sin(2*pi*1Meg*time)')
d=d.replace('V5 V5i 0 4.99647','B5 V5i 0 V=4.99647+supnoise*sin(2*pi*1Meg*time)')
d=d.replace('R10 RF_BUF RF_CMP','R10 RF_BUF PRE_CMP')
d=d.replace('.options plotwinsize=0', 'BINJ RF_CMP PRE_CMP V=rfnoise*sin(2*pi*20Meg*time)+glitch*(u(time-60u)-u(time-60.02u))\n.options plotwinsize=0')
d=d.replace('.end\n',step_params(rf)+'''
.meas tran trip_hi MAX V(outa) FROM 40u TO 100u
.meas tran trip_lo MAX V(outb) FROM 40u TO 100u
.meas tran hi MIN V(v_ov_hi) FROM 40u TO 100u
.meas tran lo MAX V(v_ov_lo) FROM 40u TO 100u
.meas tran cmp_max MAX V(rf_cmp) FROM 40u TO 100u
.meas tran cmp_min MIN V(rf_cmp) FROM 40u TO 100u
.end
''')
(OUT/'rf.net').write_text(d,encoding='ascii');(OUT/'rf_cases.json').write_text(json.dumps(rf,indent=2))
# Independent analytic audit with fixed seed. Not labelled SPICE simulation.
rng=np.random.default_rng(13112026);n=100000
out={}
for ref,rref in [('U83','R167'),('U84','R170'),('U85','R173')]:
    r=num(rref);nom=903/r+.0112
    out[ref]={'resistor_ohm':r,'ilim_nom_A':nom,'conservative_10p4_percent_range_A':[nom*.896,nom*1.104]}
fast=[]
for g,p in ((0,100),(0,10),(1,1),(1,.1)):
    # Full resistor network Monte Carlo, independent 0.1% bounded tolerances.
    rr={k:num(k)*rng.uniform(.999,1.001,n) for k in ('R11','R12','R13','R14','R154','R155','R109','R110','R15','R111','R112','R16')}
    ref=2.5*rng.uniform(.998,1.002,n);bias=ref*rr['R14']/(rr['R13']+rr['R14'])
    gain=rr['R12']/(rr['R11']+rr['R12'])*(1+rr['R154']/(rr['R155']+2) if g else 1)
    th=F.thresholds(p,g);dh=th['vdac_h']+rng.uniform(-.0015,.0015,n);dl=th['vdac_l']+rng.uniform(-.0015,.0015,n)
    hi=(ref/rr['R109']+dh/rr['R15'])/(1/rr['R109']+1/rr['R110']+1/rr['R15'])
    lo=(ref/rr['R111']+dl/rr['R16'])/(1/rr['R111']+1/rr['R112']+1/rr['R16'])
    offset=rng.uniform(-.005,.005,n)
    amp=np.minimum(hi-bias+offset,bias-lo-offset)
    ratio=(amp/(gain*.1))**2/p
    fast.append({'g':g,'limit_W':p,'trip_power_over_limit_quantiles':np.quantile(ratio,[0,.001,.5,.999,1]).tolist(),'hypotheses':'independent uniform bounded tolerances; no PCB noise; comparator offset +/-5mV assumed'})
audit={'efuses':out,'rf_monte_carlo':fast,'samples_per_range':n,'STOP_N_disables_efuses':False,'scope':'analytic screening, not hardware qualification'}
(OUT/'audit_analytique.json').write_text(json.dumps(audit,indent=2))
# Supply-only transient sweep: the load is swept, not inferred from invalid legacy current models.
base=ROOT/'hardware/simulation/ltspice/carte_actuelle'
lib=(base/'models/functional_20261103.lib').read_text()
lib=lib.replace('RREG reg OUT .1\nRPG', 'RREG reg OUT .1\nBINPUT IN VN I=max(-I(BRE),0)+2u\nRPG')
lib=lib.replace('RREG reg OUT .1\n.ends', 'RREG reg OUT .1\nBINPUT IN VN I=max(-I(BRE),0)+3m\n.ends')
lib=lib.replace('RO reg VOUT .3\n.ends', 'RO reg VOUT .3\nBINPUT VIN GND I=max(-V(reg,GND)*I(BR),0)/max(.85*V(VIN,GND),.1)+1m\n.ends')
# Replace discontinuous assumed LDO EN threshold with a smooth assumed transition.
# This is a numerical diagnostic model change, not evidence for the real start-up loop.
lib=lib.replace('if(V(EN,VN)>.9,limit(VSET,0,max(V(IN,VN)-DROP,0)),0)', 'limit((V(EN,VN)-.7)/.4,0,1)*limit(VSET,0,max(V(IN,VN)-DROP,0))')
lib=lib.replace('max(-I(BRE),0)+3m','max(-I(BRE),0)+3m*limit(V(IN,VN),0,1)')
# FLT not asserted for UVLO or current limitation (TI Table 3). Thermal latch not modeled.
lib=lib.replace('BFAULT FL GN I=if(V(ok,GN)<.5,V(FL,GN)/10,0)', 'BFAULT FL GN I=if(V(ovbad,GN)>.5,V(FL,GN)/10,0)')
(OUT/'power_functional.lib').write_text(lib)
full=(base/'verification.net').read_text()
rootrefs={ref for ref,c in cs.items() if c.find('sheetpath').get('names')=='/'}
instances=[]
for line in full.splitlines():
    tok=line.split()
    if tok and (tok[0] in rootrefs or tok[0][1:] in rootrefs): instances.append(line)
powercases=[]
for vin in (8,10,12,14.5):
    powercases.append(dict(vin=vin,i5=.15,i33=.05,ramp=.001,ripple=0))
for i5,i33 in ((.3,.05),(.4,.05),(.15,.10),(.15,.15),(.35,.12)):
    powercases.append(dict(vin=12,i5=i5,i33=i33,ramp=.001,ripple=0))
for ramp in (.00002,.005):powercases.append(dict(vin=12,i5=.15,i33=.05,ramp=ramp,ripple=0))
for ripple in (.1,.5,1):powercases.append(dict(vin=12,i5=.15,i33=.05,ramp=.001,ripple=ripple))
nodes=json.loads((base/'manifest.json').read_text())['nodes']
pwr='* Power path only; hypothetical equivalent loads, not a measured card budget\n'+step_params(powercases)+'\n'
pwr+='\n'.join(['.param TSC=1 TDS=1 TWDL=2.22m TWDU=9.35m','.include power_functional.lib',f'.include "{(base/"parts.lib").as_posix()}"',*instances])
def nodepin(ref,pin):
    return next(nodes[n.get('name')] for n in xml.findall('./nets/net') if any(p.get('ref')==ref and p.get('pin')==str(pin) for p in n.findall('node')))
pwr+=f'''
BSUP {nodepin('J4',2)} 0 V=vin*limit(time/ramp,0,1)+ripple*sin(2*pi*100k*time)
RL5 V5 0 {{5/i5}}
RL33 V3V3 0 {{3.3/i33}}
RPULL STOP_N V3V3 10k
.options plotwinsize=0 method=gear
.tran 0 50m 0 10u uic
.meas tran rail6 MIN V(V6V5) FROM 40m TO 50m
.meas tran rail5 MIN V(V5) FROM 40m TO 50m
.meas tran rail33 MIN V(V3V3) FROM 40m TO 50m
.meas tran peak6 MAX V(V6V5)
.meas tran peak5 MAX V(V5)
.meas tran peak33 MAX V(V3V3)
.meas tran input_peak MAX abs(I(BSUP))
.save V(V12) V(V6V5) V(V5) V(V3V3) V(STOP_N) I(BSUP)
.end
'''
(OUT/'power.net').write_text(pwr,encoding='ascii');(OUT/'power_cases.json').write_text(json.dumps(powercases,indent=2))
# Additional output-driver supply and hard-fault scenarios. Loss means ideal forced-low
# driver output, NOT a tested STGAP UVLO model.
extras=[]
for vh in (8,12,15,17):
    for loss in (0,1):
        c=cases[4].copy();c.update(vh=vh,loss=loss,shortser=1e12,shortshunt=1e12);extras.append(c)
for key in ('shortser','shortshunt'):
    c=extras[4].copy();c[key]=.01;c['stuck']=1;extras.append(c)
dextra=re.sub(r'(?m)^\.(?:step param k|param \w+=table\(k,).*\n','',deck)
dextra=dextra.replace('15*u(delay(V(cmds),{delay})-1.65)','vh*u(delay(V(cmds),{delay})-1.65)*(1-loss*u(time-30u))')
dextra=dextra.replace('15*u(delay(V(cmdh),{delay})-1.65)','vh*u(delay(V(cmdh),{delay})-1.65)*(1-loss*u(time-30u))')
dextra=dextra.replace('15*u(delay(V(cmdd),{delay})-1.65)','vh*u(delay(V(cmdd),{delay})-1.65)*(1-loss*u(time-30u))')
dextra=dextra.replace('.end\n',step_params(extras)+'\nRFAILSER amp trx {shortser}\nRFAILSHUNT trx 0 {shortshunt}\n.end\n')
(OUT/'ht_faults.net').write_text(dextra,encoding='ascii');(OUT/'ht_faults_cases.json').write_text(json.dumps(extras,indent=2))
# Sweep short interference pulse across carrier phase, then add reproducible pseudo-noise.
pulses=[]
for amp in (.05,.1,.3):
    for phase in (0,.25,.5,.75):
        c=rf[1].copy();c.update(glitch=amp,gt=60e-6+phase/517e3,randomscale=0);pulses.append(c)
for amp in (.01,.03,.1,.3):
    c=rf[1].copy();c.update(gt=60e-6,randomscale=amp);pulses.append(c)
dp=re.sub(r'(?m)^\.(?:step param k|param \w+=table\(k,).*\n','',d)
dp=dp.replace('u(time-60u)-u(time-60.02u)','u(time-gt)-u(time-gt-20n)')
dp=dp.replace('rfnoise*sin(2*pi*20Meg*time)+glitch*','randomscale*white(100Meg*time+1311)+rfnoise*sin(2*pi*20Meg*time)+glitch*')
dp=dp.replace('.end\n',step_params(pulses)+'\n.end\n')
(OUT/'rf_pulses.net').write_text(dp,encoding='ascii');(OUT/'rf_pulses_cases.json').write_text(json.dumps(pulses,indent=2))
for primary,alias in [('rf','rf_current'),('power','power_smooth')]:
    (OUT/(alias+'.net')).write_bytes((OUT/(primary+'.net')).read_bytes())
    (OUT/(alias+'_cases.json')).write_bytes((OUT/(primary+'_cases.json')).read_bytes())
print('HT',len(cases),'RF',len(rf));print(json.dumps(out));print(json.dumps(fast))
