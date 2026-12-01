import sys;sys.path.insert(0,'hardware/tools')
from run_ltspice_20261103 import run,ROOT
from spice_raw import read
import numpy as np
D=ROOT/'hardware/simulation/ltspice/chain_20261103/decks'
def t(name,model,div='0',rset='499k',vcc='3.3',tr='PWL(0 0 1000u 0 1000.01u 3.3 1100u 3.3 1100.01u 0 1200u 0 1200.01u 3.3)'):
    (D/(name+'.net')).write_text(f'''* t

.include ~/AppData/Local/LTspice/lib/sub/{model}.sub
Vs vcc 0 PWL(0 0 100u {vcc})
Vt trig 0 {tr}
Rset set 0 {rset}
Vd div 0 {div}
X1 trig 0 set div vcc out {model}
Rl out 0 100k
.tran 0 1500u 0 0.1u
.end
''')
    r=run(D/(name+'.net'));d=read(D/(name+'.raw'));print(name,r['completed'],max(d['v(out)']),max(d['v(set)']))
t('t6a','LTC6993-2')
t('t6b','LTC6993-1')
t('t6c','LTC6993-3',tr='PWL(0 3.3 1000u 3.3 1000.01u 0 1100u 0 1100.01u 3.3 1200u 3.3)')
t('t6d','LTC6993-2',rset='100k')
for rs in ['150k','250k','350k','450k','499k','600k']:
    n='t6_'+rs
    t(n,'LTC6993-2',rset=rs)
    d=read(D/(n+'.raw'));tt=d['time'];o=d['v(out)']
    hi=tt[o>1.65]
    print(rs, (hi[0]*1e6,hi[-1]*1e6) if len(hi) else None)
for rs in ['60k','100k','120k','130k']:
    n='t6_'+rs
    t(n,'LTC6993-2',rset=rs)
    d=read(D/(n+'.raw'));tt=d['time'];o=d['v(out)']
    import numpy as np
    idx=np.nonzero(o>1.65)[0]
    print(rs, (tt[idx[0]]*1e6,tt[idx[-1]]*1e6) if len(idx) else None)
