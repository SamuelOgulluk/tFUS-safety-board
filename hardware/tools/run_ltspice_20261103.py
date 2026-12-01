"""Run native LTspice (batch) for the 20261103 chain; results kept under hardware/simulation/ltspice/chain_20261103/."""
from pathlib import Path
import subprocess,sys,time,json,re,os,hashlib
ROOT=Path(__file__).resolve().parents[2]
EXE=Path.home()/'AppData/Local/Programs/ADI/LTspice/LTspice.exe'
def run(path,timeout=120,attempt=1):
 path=Path(path).resolve();log=path.with_suffix('.log')
 if log.exists():log.unlink()
 raw=path.with_suffix('.raw')
 if raw.exists():raw.unlink()
 si=subprocess.STARTUPINFO();si.dwFlags=subprocess.STARTF_USESHOWWINDOW;si.wShowWindow=0
 start=time.time()
 proc=subprocess.Popen('"'+str(EXE)+'" -b "'+str(path)+'"',cwd=path.parent,startupinfo=si,creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS)
 timed=False
 try:proc.wait(timeout=timeout)
 except subprocess.TimeoutExpired:timed=True;proc.kill();proc.wait(timeout=10)
 data=log.read_bytes() if log.exists() else b''
 text=data.decode('utf-16' if data.startswith(b'\xff\xfe') else 'utf-16le' if data[1:2]==b'\x00' else 'cp1252',errors='replace')
 if 'could not open input circuit' in text.lower() and attempt<4:
  time.sleep(.7);return run(path,timeout,attempt+1)
 ok=not timed and 'Total elapsed time:' in text and not any(s in text.lower() for s in ['fatal error','simulation failed','convergence failure','singular matrix','timestep too small','could not open input']) and raw.exists()
 meas={}
 for line in text.splitlines():
  m=re.match(r'^([\w]+):.*?=\s*([-+\d.eE]+)(?:\s|$)',line)
  if m and m[1]!='Options':
   try:meas[m[1].lower()]=float(m[2])
   except ValueError:pass
 return dict(file=str(path.relative_to(ROOT)),completed=ok,timed_out=timed,seconds=round(time.time()-start,1),measurements=meas,log_tail=text.splitlines()[-8:])
if __name__=='__main__':
 for a in sys.argv[1:]:
  r=run(ROOT/a,timeout=float(os.environ.get('LTSPICE_TIMEOUT','120')));print(json.dumps(r,ensure_ascii=False))
