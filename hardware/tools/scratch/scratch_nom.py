import sys;sys.path.insert(0,'hardware/tools')
from sim_chain_20261103 import *
sc=default_scen('t_nominal_fast');sc['tstop']=0.06;sc['out_on']=45e-3
p,r=run_scen(sc,timeout=300);print(r)
