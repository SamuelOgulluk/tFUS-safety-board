"""Compare RF restart after load switching to the present simultaneous restart.
Candidate only, source behaviour and transducer remain assumed, no qualification.
"""
from pathlib import Path
import sys,re,json,argparse
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'hardware/tools'))
import sim_sequence_blanking_20261112 as H
ap=argparse.ArgumentParser();ap.add_argument('--current-pulldowns',action='store_true');args=ap.parse_args()
P=ROOT/('hardware/simulation/ltspice/restart_pulldown_fix_20261113' if args.current_pulldowns else 'hardware/simulation/ltspice/gate_sequence_fix_20261113');P.mkdir(exist_ok=True)
cases=[]
for delay in (0,3.4e-6,13e-6):
    for freq in (250e3,517e3,1e6,2e6):
        for phase in (0,.25,.5,.75):cases.append({'gate_rise_delay_s':delay,'f':freq,'phase':phase})
def table(name,key):return '.param '+name+'=table(k,'+','.join(f'{i},{c[key]:.12g}' for i,c in enumerate(cases))+')'
d=H.deck('RF rising-edge delay candidate',dict(d5=False,cs='1.5n',ch='2.2n',cd='2.2n'),'lente')
d=re.sub(r'(?m)^.param emf=.*', '.param emf=219.089023\n'+table('rise_delay','gate_rise_delay_s')+'\n'+table('f','f')+'\n'+table('phase','phase'),d)
d=re.sub(r'(?m)^Venv .*', 'Venv env 0 PWL(0 1 30.02u 1 30.56u 0 {60u+rise_delay+150n} 0 {60u+rise_delay+450n} 1)',d)
d=d.replace('sin(2*pi*{f}*time)','sin(2*pi*{f}*time+2*pi*phase)')
d=d.replace('.tran 0 7.5e-05 0 2n','.tran 0 100u 0 2n')
if args.current_pulldowns:
    for line in ['Rpds g_s ssrc','Rpdh g_h hsrc','Rpdd g_d dsrc']:
        assert line+' 100k' in d
        d=d.replace(line+' 100k',line+' 10k')
d=d.replace('.end\n',f'''.step param k 0 {len(cases)-1} 1
BVTRX vt 0 V=abs(V(nl))
BVDS1 vd1 0 V=abs(V(amp,ssrc))
BVDS2 vd2 0 V=abs(V(trx,ssrc))
BG1 gs 0 V=V(g_s,ssrc)
BG3 gd 0 V=V(g_d,dsrc)
BGAP gap 0 V=if((V(gs)<3.5)&(V(gd)<3.5)&(V(env)>.05),1,0)
.meas tran trx_restart_peak MAX V(vt) FROM 60u TO 100u
.meas tran series_vds_peak MAX V(vd1)
.meas tran series2_vds_peak MAX V(vd2)
.meas tran open_rf INTEG V(gap) FROM 60u TO 100u
.save V(vt) V(vd1) V(vd2) V(gap) V(gs) V(gd) V(env)
.end
''')
(P/'restart_delay.net').write_text(d,encoding='ascii');(P/'cases.json').write_text(json.dumps(cases,indent=2))
print('Generated',len(cases),'restart cases')
