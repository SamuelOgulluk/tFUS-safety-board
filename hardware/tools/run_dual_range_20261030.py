import subprocess,json,re,time
from pathlib import Path
S=Path('hardware/simulation/ltspice/dual_range_20261030').resolve();exe=__import__('os').path.expanduser('~/AppData/Local/Programs/ADI/LTspice/LTspice.exe');rs=[]
for c in json.loads((S/'cases.json').read_text()):
 source=S/(c['name']+'.net');target=S/(c['name']+'.cir');target.write_bytes(source.read_bytes());logpath=S/(c['name']+'.log');old=logpath.read_text(errors='replace') if logpath.exists() else ''
 if 'final:' not in old:
  si=subprocess.STARTUPINFO();si.dwFlags|=subprocess.STARTF_USESHOWWINDOW;si.wShowWindow=0
  try:p=subprocess.run([exe,'-b','-Run',c['name']+'.cir'],cwd=S,startupinfo=si,timeout=25,capture_output=True);status=p.returncode
  except subprocess.TimeoutExpired:status='timeout'
 else:status='completed_previously'
 log=logpath.read_text(errors='replace') if logpath.exists() else ''
 vals={m.group(1):float(m.group(2)) for m in re.finditer(r'(?m)^(out_hi|out_lo|in_hi|in_lo|bias_hi|bias_lo|trip_peak|final):.*?=\s*([-+\d.eE]+)',log)}
 rs.append(dict(c,status=status,measures=vals));(S/'results.json').write_text(json.dumps(rs,indent=2));print(c['name'],status,vals,flush=True)
