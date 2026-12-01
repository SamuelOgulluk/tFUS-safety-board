import sys,math;sys.path.insert(0,'hardware/tools')
from sim_chain_20261103 import *
sc=default_scen('t_rf1');sc['tstop']=0.365
P=1.0
sc['rf1']=dict(f=517e3,v0=0.1*math.sqrt(P),t0=0.36,dur=40e-6)
p,r=run_scen(sc,timeout=600);print(r['completed'],r['seconds'])
