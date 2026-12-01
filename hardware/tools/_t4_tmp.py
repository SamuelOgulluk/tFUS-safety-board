import sys
sys.path.insert(0,'hardware/tools'); from _lt import run_ltspice
import spice_raw, numpy as np
D='hardware/simulation/ltspice/carte_integrale_20261130/'
print(run_ltspice(D+'bench_nominal_400k.net',2400),flush=True)
d=spice_raw.read(D+'bench_nominal_400k.raw'); t=d['time']; print(len(t),t[-1])
for x in np.arange(24e-3,42.01e-3,1e-3):
    i=min(int(np.searchsorted(t,x)),len(t)-1)
    print('%.0fms'%(x*1e3),{k[2:-1]:round(float(d[k][i]),2) for k in ['v(pwr5_ok)','v(wd_ok)','v(config_ok)','v(clear_n)','v(armed)','v(blanking)','v(txgatein)','v(txgateout)','v(ov_trip)','v(trx_cut_ok)','v(tomco_shutdown_n)'] if k in d})
