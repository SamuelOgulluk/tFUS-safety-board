"""Run native LTspice with bounded execution and explicit result status."""
from pathlib import Path
import subprocess,sys,time,json,re,os,hashlib
ROOT=Path(__file__).resolve().parents[2]
EXE=Path.home()/'AppData/Local/Programs/ADI/LTspice/LTspice.exe'
def run(path,timeout=90,attempt=1):
 path=Path(path).resolve();log=path.with_suffix('.log');deck_hash=hashlib.sha256(path.read_bytes()).hexdigest();source_hash=hashlib.sha256((ROOT/'hardware/simulation/ltspice/source_netlist.xml').read_bytes()).hexdigest()
 if log.exists():log.rename(log.with_suffix('.previous.log')) if not log.with_suffix('.previous.log').exists() else log.unlink()
 si=subprocess.STARTUPINFO();si.dwFlags=subprocess.STARTF_USESHOWWINDOW;si.wShowWindow=0
 # This LTspice installation intermittently misopens .cir inputs as .log.
 # A byte-identical native .net input avoids that extension handling issue.
 deck=path
 if path.suffix.lower()=='.cir':
  deck=path.with_suffix('.net');deck.write_bytes(path.read_bytes())
 command='"'+str(EXE)+'" -b "'+str(deck)+'"'
 start=time.time();proc=subprocess.Popen(command,cwd=path.parent,startupinfo=si,creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS)
 timed=False
 try:proc.wait(timeout=timeout)
 except subprocess.TimeoutExpired:timed=True;proc.kill();proc.wait(timeout=10)
 data=log.read_bytes() if log.exists() else b''
 text=data.decode('utf-16' if data.startswith(b'\xff\xfe') else 'utf-16le' if data[1:2]==b'\x00' else 'cp1252',errors='replace')
 if 'could not open input circuit' in text.lower() and attempt<4:
  time.sleep(.7)
  return run(path,timeout,attempt+1)
 success=not timed and proc.returncode==0 and 'Total elapsed time:' in text and not any(s in text.lower() for s in ['fatal error','singular matrix','timestep too small','could not open input']) and path.with_suffix('.raw').exists()
 measures={}
 for line in text.splitlines():
  m=re.match(r'^([\w]+):.*?=\s*([-+\d.eE]+)(?:\s|$)',line)
  if m and m[1]!='Options':
   try:measures[m[1]]=float(m[2])
   except ValueError:pass
  else:
   m=re.match(r'^([\w]+)=([-+\d.eE]+)(?:\s|$)',line)
   if m:
    try:measures[m[1]]=float(m[2])
    except ValueError:pass
 reached=None
 if success:
  try:
   from spice_raw import read
   reached=float(read(path.with_suffix('.raw'))['time'][-1])
  except Exception:success=False
 result=dict(file=str(path.relative_to(ROOT)),deck_sha256=deck_hash,source_sha256=source_hash,completed=success,reached_time_s=reached,timed_out=timed,exit_code=proc.returncode,seconds=round(time.time()-start,2),launch_attempt=attempt,measurements=measures,log_tail=text.splitlines()[-18:])
 (ROOT/'hardware/simulation/ltspice/results'/f'{path.stem}.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf8')
 return result
if __name__=='__main__':
 results=[]
 for arg in sys.argv[1:]:
  r=run(ROOT/arg,timeout=float(os.environ.get('LTSPICE_TIMEOUT','45')));results.append(r);print(json.dumps(r,ensure_ascii=False),flush=True)
 out=ROOT/'hardware/simulation/ltspice/results/last_run.json';out.write_text(json.dumps(results,indent=2,ensure_ascii=False),encoding='utf8')
