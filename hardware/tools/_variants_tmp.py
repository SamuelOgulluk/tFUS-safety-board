import subprocess, sys, os, time
sys.path.insert(0,'hardware/tools'); import spice_raw
D='hardware/simulation/ltspice/carte_integrale_20261130/'
LT='~/AppData/Local/Programs/ADI/LTspice/LTspice.exe'
lines=[l for l in open(D+'parasitics.inc').read().splitlines() if l.startswith('C')]
def val(l): 
    v=l.split()[-1]; return float(v[:-1])
def series(ls,r):
    out=[]
    for l in ls:
        n,a,b,v=l.split(); out+=['R%s_s %s %s_m %s'%(n,a,n,r),'%s %s_m %s %s'%(n,n,b,v)]
    return out
variants={
 'CPG only':[l for l in lines if l.startswith('CPG')],
 'all, 2 ohm series':series(lines,2),
 'CPG + CPC>=0.3pF, 2 ohm series':series([l for l in lines if l.startswith('CPG') or val(l)>=0.3],2),
 'all, 20 ohm series':series(lines,20),
}
def run(sub):
    open(D+'par_test.inc','w').write('\n'.join(sub)+'\n')
    subprocess.run([sys.executable,'hardware/tools/build_integrale_bench_20261130.py','--real-startup','--tend','6e-3','--kick0','1','--tmax','5e-6','--nostar','--parfile','par_test.inc'],capture_output=True)
    for f in ('bench_nominal_400k.log','bench_nominal_400k.raw'):
        try: os.remove(D+f)
        except OSError: pass
    time.sleep(1)
    pr=subprocess.Popen([LT,'-b',os.path.abspath(D+'bench_nominal_400k.net')])
    t0=time.time()
    while pr.poll() is None and time.time()-t0<170: time.sleep(2)
    hung=pr.poll() is None
    if hung:
        subprocess.run(['taskkill','/F','/IM','LTspice.exe'],capture_output=True); time.sleep(2)
    try: end=spice_raw.read(D+'bench_nominal_400k.raw')['time'][-1]
    except Exception: end=0
    return (not hung) and end>5.9e-3, end, time.time()-t0
for k,v in variants.items():
    ok,end,dur=run(v); print(k,'->','PASS' if ok else 'HANG',round(end*1e3,4),'ms in',round(dur),'s',flush=True)
