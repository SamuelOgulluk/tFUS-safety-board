"""Run local checks; no Windows security changes, flashing or serial connection."""
from pathlib import Path
import subprocess,sys,json
R=Path(__file__).resolve().parent
steps=[('build production',[sys.executable,str(R/'build.py')]),('build bench',[sys.executable,str(R/'build.py'),'--bench']),
 ('build UART1',[sys.executable,str(R/'build.py'),'--uart','1']),
 ('C tests',[sys.executable,str(R/'tools/test.py')]),('Python adapter',[sys.executable,str(R/'tools/test_client_python.py')]),
 ('C/Python integration',[sys.executable,str(R/'tools/test_integration.py')]),('resources',[sys.executable,str(R/'tools/audit_resources.py')]),('hardware interface',[sys.executable,str(R/'tools/audit_hardware.py')])]
results=[];native_blocked=False
for name,cmd in steps:
 print('\n'+name,flush=True)
 if name=='C/Python integration' and native_blocked:
  results.append({'step':name,'exit_code':2,'blocked':True,'reason':'Native C tests blocked by application control in this run; integration server not launched'})
  continue
 p=subprocess.run(cmd,cwd=R.parents[1]);row={'step':name,'exit_code':p.returncode}
 if name=='C tests' and p.returncode==2:
  record=json.loads((R/'build/tests/native_latest_attempt.json').read_text())
  native_blocked=record.get('blocked',False) and record.get('windows_error')==4551
  row['blocked']=native_blocked
 results.append(row)
(R/'build/check_results.json').write_text(json.dumps(results,indent=2));print(json.dumps(results,indent=2));sys.exit(any(s['exit_code'] for s in results))
