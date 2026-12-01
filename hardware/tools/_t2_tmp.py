import sys, subprocess
sys.path.insert(0,'hardware/tools'); from _lt import run_ltspice
import spice_raw, numpy as np
D='hardware/simulation/ltspice/carte_integrale_20261130/'
subprocess.run([sys.executable,'hardware/tools/build_integrale_bench_20261130.py','--real-startup','--tend','14e-3','--kick0','1','--tmax','5e-6','--parfile','par_crit.inc'],capture_output=True)
print('crit caps + star:',run_ltspice(D+'bench_nominal_400k.net',500),flush=True)
d=spice_raw.read(D+'bench_nominal_400k.raw'); t=d['time']; print(len(t),t[-1])
for x in np.arange(2e-3,14.01e-3,2e-3):
    i=min(int(np.searchsorted(t,x)),len(t)-1)
    print('%.0fms'%(x*1e3),{k[2:-1]:round(float(d[k][i]),2) for k in ['v(v6v5)','v(v5)','v(v3v3)','v(pwr5_ok)','v(stop_n)','v(wd_ok)','v(clear_n)','v(hw_supply_ok)','v(config_ok)','v(armed)'] if k in d})
