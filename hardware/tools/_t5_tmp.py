import sys, subprocess
sys.path.insert(0,'hardware/tools'); from _lt import run_ltspice
import spice_raw, numpy as np
D='hardware/simulation/ltspice/carte_integrale_20261130/'
subprocess.run([sys.executable,'hardware/tools/build_integrale_bench_20261130.py','--tend','40e-3','--tmax','2e-6','--saveall'],capture_output=True)
print(run_ltspice(D+'bench_nominal_400k.net',900),flush=True)
d=spice_raw.read(D+'bench_nominal_400k.raw'); t=d['time']; print(len(t),t[-1])
keys=['v(arm_sw)','v(hw_ack_rc)','v(hw_ack_n)','v(hw_ack)','v(hw_master_d)','v(hw_busy)','v(rf_present)','v(hw_gate_actual)','v(hw_rf_activity)','v(out)','v(clear_n)','v(armed)','v(fault_any)','v(rf_events)','v(ov_ok)','v(ov_trip_str)']
for x in (30e-3,33e-3,34e-3,34.6e-3,35e-3,35.5e-3,36e-3,37e-3,37.6e-3,38e-3,39e-3):
    i=min(int(np.searchsorted(t,x)),len(t)-1)
    print('%.1fms'%(x*1e3),{k[2:-1]:round(float(d[k][i]),2) for k in keys if k in d})
