import sys;sys.path.insert(0,'hardware/tools')
from run_ltspice_20261103 import run,ROOT
from spice_raw import read
D=ROOT/'hardware/simulation/ltspice/chain_20261103/decks'
def t(name,lib,inp,uic=''):
    (D/(name+'.net')).write_text(f'''* t
.include ../models/{lib}
V3 v3 0 3.3
Vp ip 0 {inp[0]}
Vm im 0 {inp[1]}
X1 ip im 0 v3 0 out TLV3501_TLV3501
Rl out 0 100k
.tran 0 1m 0 100u {uic}
.end
''')
    r=run(D/(name+'.net'));d=read(D/(name+'.raw'));print(name,r['completed'],r['seconds'],len(d['time']),d['v(out)'][-1])
t('tl1','TLV3501_LT.lib',('1.0','1.2'))
t('tl2','TLV3501_LT.lib',('1.0','1.2'),'uic')
t('tl3','TLV3501_LT.lib',('1.3','1.2'))
