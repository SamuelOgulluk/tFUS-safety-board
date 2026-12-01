import sys;sys.path.insert(0,'hardware/tools')
from sim_chain_20261103 import *
base=['U1','U7','U80','U38','U30']
allx=['U1','U7','U80','U38','U30','U47','U53','U58','U74','U75','U76','U27','U31','U66','U78','U79','U81','U18','U44','U45','U63','U64','U65','U43','U12','U13','U14','U32','U33','U77','U8','U9','U29','U46','U17','U28','U4','U5','Q1']
for k in sys.argv[1:]:
    keep=base+k.split(',')
    sc=default_scen('c_'+k.replace(',','_'));sc['tstop']=2e-3;sc['exclude']=[r for r in allx if r not in keep]
    p,r=run_scen(sc,timeout=60);print(k,r['completed'],r['timed_out'],r['seconds'],r['log_tail'][-3:-1])
