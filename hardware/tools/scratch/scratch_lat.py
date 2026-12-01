import sys;sys.path.insert(0,'hardware/tools')
from sim_chain_20261103 import *
R=Raw(CH/'decks'/(sys.argv[1]+'.raw'));t0=float(sys.argv[2])
for n,lv,r in [('OV_TRIP',1.65,True),('OV_TRIP_STR',1.65,True),('OV_OK',1.65,False),('FAULT_ANY',1.65,True),('CLEAR_N',1.65,False),('Blanking',1.65,False),('TXgateOut',0.8,False),('ARMED',1.65,False),('RF_EVENTS',1.65,True),('RF_PRESENT',1.65,True)]:
    x=R.cross(n,lv,t0-1e-6,rising=r);print(n,None if x is None else round((x-t0)*1e9,1),'ns')
print('rf_cmp max',R.extreme('RF_CMP',t0,t0+10e-6),'min',R.extreme('RF_CMP',t0,t0+10e-6,min))
