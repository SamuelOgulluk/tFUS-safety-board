import sys;sys.path.insert(0,'hardware/tools')
from sim_chain_20261103 import *
ts=float(sys.argv[1])
sc=default_scen('e_time');sc['tstop']=ts
p,r=run_scen(sc,timeout=900);print(ts,r['completed'],r['seconds'])
