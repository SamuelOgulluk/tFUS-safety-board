import sys;sys.path.insert(0,'hardware/tools')
from sim_chain_20261103 import *
tests={'none':[],'noWD':['U43'],'noTLV':['U13','U14','U33'],'noOPA':['U12','U32'],'no6993':['U46'],'noDAC':['U17'],'noADL':['U8','U9'],'noSSR':['U4','U5'],'logic':['U47','U53','U58','U74','U75','U76','U27','U31','U66','U78','U79','U81'],'sup':['U18','U44','U45','U63','U64','U65']}
for k in sys.argv[1:]:
    sc=default_scen('s_'+k);sc['tstop']=8e-3;sc['exclude']=tests[k]
    p,r=run_scen(sc,timeout=200)
    R=Raw(CH/'decks'/('s_'+k+'.raw')) if r['completed'] else None
    print(k,r['completed'],r['seconds'],len(R.t) if R else None,flush=True)
