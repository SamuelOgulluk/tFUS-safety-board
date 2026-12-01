import subprocess, sys, os, re, time
sys.path.insert(0,'hardware/tools'); import spice_raw
D='hardware/simulation/ltspice/carte_integrale_20261130/'
LT='~/AppData/Local/Programs/ADI/LTspice/LTspice.exe'
lines=[l for l in open(D+'parasitics.inc').read().splitlines() if l.startswith('C')]
def run(sub):
    open(D+'par_test.inc','w').write('\n'.join(sub)+'\n')
    subprocess.run([sys.executable,'hardware/tools/build_integrale_bench_20261130.py','--real-startup','--tend','5.6e-3','--kick0','1','--tmax','5e-6','--nostar','--parfile','par_test.inc'],capture_output=True)
    for f in ('bench_nominal_400k.log','bench_nominal_400k.raw'):
        try: os.remove(D+f)
        except OSError: pass
    pr=subprocess.Popen([LT,'-b',os.path.abspath(D+'bench_nominal_400k.net')])
    t0=time.time()
    while pr.poll() is None and time.time()-t0<130: time.sleep(2)
    hung=pr.poll() is None
    if hung:
        subprocess.run(['taskkill','/F','/IM','LTspice.exe'],capture_output=True); time.sleep(2)
    try: end=spice_raw.read(D+'bench_nominal_400k.raw')['time'][-1]
    except Exception: end=0
    ok=(not hung) and end>5.5e-3
    print(len(sub),'lines ->','PASS' if ok else 'HANG', round(end*1e3,4),flush=True)
    return ok
print('all:',run(lines))
lo=lines
bad=lines
while len(bad)>1:
    h=len(bad)//2; a,b=bad[:h],bad[h:]
    if not run(a): bad=a
    elif not run(b): bad=b
    else:
        print('both halves pass: interaction'); break
print('culprit candidates:',bad[:10])
