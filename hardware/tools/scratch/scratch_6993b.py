import sys;sys.path.insert(0,'hardware/tools')
from run_ltspice_20261103 import run,ROOT
from spice_raw import read
import numpy as np
D=ROOT/'hardware/simulation/ltspice/chain_20261103/decks'
trs=[]
for k in range(1,60):
    t0=k*0.5e-3
    trs.append(f'{t0:.9g} 0 {t0+1e-8:.9g} 3.3 {t0+2e-6:.9g} 3.3 {t0+2e-6+1e-8:.9g} 0')
(D/'t6e.net').write_text('''* t
.include ../models/LTC6993-2.sub
Vs vcc 0 PWL(0 0 100u 3.3)
Vt trig 0 PWL(0 0 '''+' '.join(trs)+''')
Rset set 0 499k
X1 trig 0 set 0 vcc out LTC6993-2
Rl out 0 100k
.tran 0 30m 0 0.5u
.end
''')
r=run(D/'t6e.net');d=read(D/'t6e.raw');t=d['time'];o=d['v(out)']
up=[t[i]for i in range(1,len(t)) if o[i-1]<1.65<=o[i]];dn=[t[i]for i in range(1,len(t)) if o[i-1]>=1.65>o[i]]
print(r['completed'],[round(x*1e6,1) for x in up[:6]],[round(x*1e6,1) for x in dn[:6]])
