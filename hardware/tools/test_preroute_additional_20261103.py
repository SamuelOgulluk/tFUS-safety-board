from pathlib import Path
import sys,json
sys.path.insert(0,'hardware/tools');from sim_preroute_logic_20261103 import *
r=[]
cases=[('logic_gain_j1',dict(gain_req_changes=[(.36,1,0)]),.365,True),('logic_gain_j2',dict(gain_req_changes=[(.36,2,0)]),.365,True),('logic_act_fault',dict(forces=[dict(node='GAIN_J1_ACT',v=0,on=.36,ron=.05)]),.365,True),('logic_watchdog',dict(wd=[(.052,.36,.004,.5)]),.385,True),('logic_below_limit',dict(rf1=dict(f=517e3,v0=.05,t0=.36,dur=50e-6)),.365,False),('logic_100W',dict(rng1=0,rng2=0,p1=50,p2=50,rf1=dict(f=517e3,v0=1,t0=.36,dur=50e-6)),.365,True),('logic_estop2',dict(loop2_open=[(.36,.39)]),.365,None)]
for name,kw,stop,trip in cases:
 sc=default_scen(name);sc.update(tstop=stop);sc.update(kw);p,run=run_scen(sc,timeout=60);rec=dict(case=name,run=run,scope='Logic only; eFuse stages bypassed')
 if run['completed']:
  a=Raw(p.with_suffix('.raw'));rec['pre']={n:a.at(n,.359) for n in ['ARMED','TXgateOut','TOMCO_SHUTDOWN_N']};rec['post']={n:a.at(n,stop-.001) for n in ['ARMED','TXgateOut','TOMCO_SHUTDOWN_N']}
  rec['pass']=rec['pre']['ARMED']>2 and (rec['post']['TOMCO_SHUTDOWN_N']<.8 if trip is None else (rec['post']['ARMED']<.8 and rec['post']['TXgateOut']<.8) if trip else (rec['post']['ARMED']>2 and rec['post']['TXgateOut']>2))
 else:rec['pass']=False
 r.append(rec);(CH/'additional.json').write_text(json.dumps(r,indent=2));print(name,run['completed'],rec['pass'],flush=True)
 if not run['completed']:break
