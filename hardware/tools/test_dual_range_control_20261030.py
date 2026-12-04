from pathlib import Path
import subprocess,re,json
S=Path('hardware/simulation/ltspice/dual_range_20261030').resolve();si=subprocess.STARTUPINFO();si.dwFlags|=subprocess.STARTF_USESHOWWINDOW
p=subprocess.run([__import__('os').path.expanduser('~/AppData/Local/Programs/ADI/LTspice/LTspice.exe'),'-b','-Run','range_control_v1.net'],cwd=S,startupinfo=si,timeout=25)
log=(S/'range_control_v1.log').read_text();v={m.group(1):float(m.group(2)) for m in re.finditer(r'(?m)^(\w+):.*?=\s*([-+\d.eE]+)',log)}
high=['armed_initial','actual1_after_commit','rearmed1','actual2_after_commit','rearmed2','rearmed_after_glitch']
assert len(v)==16,v
for n,x in v.items():assert (x>2.5 if n in high else abs(x)<.1),(n,x)
(S/'control_results.json').write_text(json.dumps(dict(measures=v,all_16_checks_passed=True,model='functional, not vendor timing'),indent=2));print('16 range-control checks passed')
