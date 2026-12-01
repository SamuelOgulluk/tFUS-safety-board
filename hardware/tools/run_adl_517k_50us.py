from pathlib import Path
import subprocess,time,json,concurrent.futures,sys
sys.path.insert(0,'hardware/tools');from spice_raw import read
O=Path('hardware/simulation/ltspice/adl5511_517k_50us').resolve();exe=Path.home()/'AppData/Local/Programs/ADI/LTspice/LTspice.exe';cases=json.loads((O/'cases.json').read_text());results=[]
def run(c):
 p=O/(c['name']+'.net');si=subprocess.STARTUPINFO();si.dwFlags=subprocess.STARTF_USESHOWWINDOW;si.wShowWindow=0;t=time.time();proc=subprocess.Popen('"'+str(exe)+'" -b -Run "'+p.name+'"',cwd=O,startupinfo=si,creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS)
 try:rc=proc.wait(timeout=45)
 except subprocess.TimeoutExpired:proc.kill();proc.wait();return dict(name=c['name'],completed=False,error='timeout')
 log=p.with_suffix('.log');b=log.read_bytes() if log.exists() else b'';txt=b.decode('utf-16' if b.startswith(b'\xff\xfe') else 'utf-16le' if b[1:2]==b'\x00' else 'cp1252',errors='replace');raw=p.with_suffix('.raw');ok=rc==0 and 'Total elapsed time:' in txt and raw.exists();r=dict(name=c['name'],completed=ok,return_code=rc,seconds=round(time.time()-t,3))
 if ok:
  d=read(raw);r['last_time_s']=float(d['time'][-1]);r['points']=len(d['time']);expected=1.3e-3 if c['name'].startswith('train') else 100e-6+c['width_us']*1e-6+300e-6;r['completed']=abs(r['last_time_s']-expected)<1e-10
 else:r['log_tail']=txt[-1800:]
 return r
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
 for r in pool.map(run,cases):results.append(r);print(json.dumps(r),flush=True)
(O/'run_results.json').write_text(json.dumps(results,indent=2),encoding='utf8')
assert all(r['completed'] for r in results),'LTspice run failure'
