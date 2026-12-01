"""Compare propagation delay of the original TI TLV3501 core (lossless line) with the adapted copy (RC) used in the board decks."""
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_ltspice_20261103 import run, ROOT
from spice_raw import read
import numpy as np
D = ROOT / 'hardware/simulation/ltspice/chain_20261103/decks'
out = {}
for tag, lib in (('orig', 'TLV3501_LT_original.lib'), ('adapted', 'TLV3501_LT.lib')):
    for over in (0.010, 0.050):
        name = f'cmp_tlv_{tag}_{int(over*1000)}mV'
        (D / (name + '.net')).write_text(f'''* TLV3501 core propagation delay, overdrive {over*1e3:g} mV, 3.3 V supply
.include ../models/{lib}
V3 v3 0 3.3
Vm im 0 1.25
Vp ip 0 PWL(0 1.0 100n 1.0 100.001n {1.25+over+0.003} 400n {1.25+over+0.003} 400.001n 1.0)
X1 ip im 0 v3 0 out TLV3501_TLV3501
Rl out 0 100k
.tran 0 700n 0 0.2n
.end
''')
        r = run(D / (name + '.net'))
        d = read(D / (name + '.raw'))
        t, o = d['time'], d['v(out)']
        up = [t[i] for i in range(1, len(t)) if o[i-1] < 1.65 <= o[i]]
        dn = [t[i] for i in range(1, len(t)) if o[i-1] >= 1.65 > o[i]]
        out[name] = dict(rise_delay_ns=None if not up else round((up[0] - 100.001e-9) * 1e9, 2), fall_delay_ns=None if not dn else round((dn[0] - 400.001e-9) * 1e9, 2), points=len(t), completed=r['completed'])
        print(name, out[name], flush=True)
(ROOT / 'hardware/simulation/ltspice/chain_20261103/results/tlv_adaptation.json').write_text(json.dumps(out, indent=1))
