import sys;sys.path.insert(0,'hardware/tools')
from sim_chain_20261103 import *
R=Raw(CH/'decks'/(sys.argv[1]+'.raw'))
names=sys.argv[3].split(',')
ts=[float(x) for x in sys.argv[2].split(',')]
print('t(ms)',*names)
for t in ts:
    print(round(t*1e3,3),*[round(R.at(n,t),3) for n in names])
