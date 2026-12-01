import sys,os;sys.path.insert(0,'hardware/tools')
from sim_chain_20261103 import *
groups=dict(
 power=['U1','U7','U80','U38','U30'],
 logic=['U47','U53','U58','U74','U75','U76','U27','U31','U66','U78','U79','U81'],
 sup=['U18','U44','U45','U63','U64','U65','U43'],
 rfa=['U12','U13','U14','U32','U33','U77','U8','U9','U29','U46'],
 dac=['U17','U28'],ssr=['U4','U5','Q1'])
allx=sum(groups.values(),[])
import itertools
def trial(name,keep):
    sc=default_scen(name);sc['tstop']=2e-3;sc['exclude']=[r for r in allx if not any(r in groups[k] for k in keep)]
    p,r=run_scen(sc,timeout=60);print(name,keep,r['completed'],r['timed_out'],r['seconds'],r['log_tail'][-2:])
for k in sys.argv[1:]:
    trial('b_'+k.replace(',','_'),k.split(','))
