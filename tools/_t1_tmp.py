import sys, subprocess
sys.path.insert(0,'tools'); from _lt import run_ltspice
D='simulation/ltspice/carte_integrale_20261130/'
for par in ('par_crit.inc','parasitics.inc'):
    subprocess.run([sys.executable,'tools/build_integrale_bench_20261130.py','--real-startup','--tend','8e-3','--kick0','1','--tmax','5e-6','--nostar','--parfile',par],capture_output=True)
    print(par,run_ltspice(D+'bench_nominal_400k.net',300),flush=True)
