import sys, subprocess
sys.path.insert(0,'hardware/tools'); from _lt import run_ltspice
import spice_raw, numpy as np
D='hardware/simulation/ltspice/carte_integrale_20261130/'
subprocess.run([sys.executable,'hardware/tools/build_integrale_bench_20261130.py','--tend','40e-3','--tmax','2e-6','--saveall'],capture_output=True)
print(run_ltspice(D+'bench_nominal_400k.net',900),flush=True)
d=spice_raw.read(D+'bench_nominal_400k.raw'); t=d['time']; print(len(t),t[-1])
i0=np.searchsorted(t,36.5e-3); i1=np.searchsorted(t,39.5e-3)
for k in ('v(pwr5_ok)','v(stop_n)','v(armed)','v(clear_n)','v(blanking)'):
    v=d[k][i0:i1]; print(k,'min',round(float(v.min()),3),'max',round(float(v.max()),3))
for x in np.arange(36.0e-3,40.01e-3,0.5e-3):
    i=min(int(np.searchsorted(t,x)),len(t)-1)
    print('%.1f'%(x*1e3),{k[2:-1]:round(float(d[k][i]),1) for k in ['v(armed)','v(blanking)','v(clear_n)','v(pwr5_ok)','v(out)','v(txgateout)','v(rf_present)','v(tomco_shutdown_n)'] if k in d})
