import sys;sys.path.insert(0,'hardware/tools')
import sim_chain_20261103 as S
from sim_chain_20261103 import *
sc=default_scen('e_opt');sc['tstop']=1e-3
variant=sys.argv[1]
orig=S.build_deck
p=build_deck(sc)
t=p.read_text()
if variant=='trap': t=t.replace('method=gear','method=trap')
if variant=='ramp': t=t.replace('PWL(0 0\n+ 0.0002 12)','PWL(0 0 2m 12)') if False else t.replace('0.0002 12','0.0009 12')
if variant=='tol': t=t.replace('reltol=.003','reltol=.01')
if variant=='nogear': t=t.replace('method=gear','')
p.write_text(t)
r=run_spice(p,timeout=200);print(variant,r['completed'],r['seconds'])
