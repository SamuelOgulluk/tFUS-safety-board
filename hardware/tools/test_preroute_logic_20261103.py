from pathlib import Path
import sys,json
sys.path.insert(0,'hardware/tools');from sim_preroute_logic_20261103 import *
r=[]
for name,kw in [('logic_cfg',dict(cs_low=[(.36,.360001)])),('logic_j1',dict(rf1=dict(f=517e3,v0=.1,t0=.36,dur=50e-6))),('logic_j2',dict(rf2=dict(f=517e3,v0=.1,t0=.36,dur=50e-6))),('logic_estop',dict(loop1_open=[(.36,.38)]))]:
 sc=default_scen(name);sc.update(tstop=.365);sc.update(kw);p,run=run_scen(sc,timeout=60)
 rec=dict(case=name,run=run,scope='Logic regression only: eFuse power stages bypassed, no hardware qualification')
 if run['completed']:
  a=Raw(p.with_suffix('.raw'));rec['pre']={n:a.at(n,.359) for n in ['ARMED','TXgateOut','CLEAR_N']};rec['post']={n:a.at(n,.364) for n in ['ARMED','TXgateOut','CLEAR_N']};rec['pass']=rec['pre']['ARMED']>2 and rec['pre']['TXgateOut']>2 and rec['post']['ARMED']<.8 and rec['post']['TXgateOut']<.8
 else:rec['pass']=False
 r.append(rec);(CH/'regression.json').write_text(json.dumps(r,indent=2));print(name,run['completed'],rec['pass'],flush=True)
 if not run['completed']:break
