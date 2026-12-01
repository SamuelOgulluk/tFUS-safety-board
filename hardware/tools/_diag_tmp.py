import sys, subprocess
sys.path.insert(0,'hardware/tools'); from _lt import run_ltspice
import spice_raw, numpy as np
D='hardware/simulation/ltspice/carte_integrale_20261130/'
subprocess.run([sys.executable,'hardware/tools/build_integrale_bench_20261130.py','--real-startup','--tend','6e-3','--kick0','1','--tmax','5e-6','--nostar','--parfile','par_crit.inc','--saveall'],capture_output=True)
print(run_ltspice(D+'bench_nominal_400k.net',200))
d=spice_raw.read(D+'bench_nominal_400k.raw'); t=d['time']; print(len(t),t[-1])
out=[]
for k,v in d.items():
    if k=='time': continue
    seg=v[-30:].astype(float); amp=seg.max()-seg.min(); flick=int(np.sum(np.abs(np.diff(np.sign(np.diff(seg))))>1))
    if flick>4 and amp>1e-7: out.append((flick,float(amp),k))
for x in sorted(out,key=lambda z:-z[1])[:30]: print(x)
