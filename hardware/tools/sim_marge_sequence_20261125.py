"""Reproducible finite stress envelope. Subsystem tests, not a qualification of the full PCB."""
from pathlib import Path
import sys,json,re,xml.etree.ElementTree as E
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'hardware/tools'))
OUT=ROOT/'hardware/simulation/ltspice/sequence_margin_20261125';OUT.mkdir(exist_ok=True)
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
VARS={'A_fitted':dict(cs=1.51e-9,ch=2.66e-9,cd=num('C198')*1.0),'B_margin':dict(cs=1.84e-9,ch=3.43e-9,cd=3.3e-9*1.0)}
for name,v in VARS.items():
    for phase in (0,.25,.5,.75):
        cases.append(dict(f=517e3,p=120,phase=phase,cs=v['cs'],ch=v['ch'],cd=v['cd'],c0=2e-9,rl=50,noise=0,stuck=0,delay=75e-9))
    for key,val in (('stuck',1),('rl',1e9),('rl',.05),('delay',130e-9)):
        c=cases[-4].copy();c[key]=val;cases.append(c)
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
