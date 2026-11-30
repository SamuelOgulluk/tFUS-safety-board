from pathlib import Path
import subprocess,sys,os,json,time
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R));import build
B=R/'build/tests';B.mkdir(exist_ok=True,parents=True)
meta=build.generate(R/'profiles/bench_example.json',B/'profile.c')
exe=B/'test_firmware.exe';flags=['-std=c11','-O2','-g','-Wall','-Wextra','-Werror','-Wno-misleading-indentation','-Iinclude']
build.run([build.ZIG,'cc',*flags,'tests/test_firmware.c','tests/test_monitors.c','src/safety_core.c','src/integrity.c','src/crc32.c','src/flow_monitor.c','src/wire.c','src/devices.c','src/app.c',B/'profile.c','-o',exe])
t=time.time()
try:p=subprocess.run([str(exe)],cwd=R,capture_output=True,text=True,timeout=60)
except OSError as exc:
 (B/'native_latest_attempt.json').write_text(json.dumps({'blocked':True,'windows_error':getattr(exc,'winerror',None),'reason':str(exc)},indent=2));print('Native test launch blocked by Windows:',exc);sys.exit(2)
print(p.stdout,p.stderr);(B/'test_results.json').write_text(json.dumps({'exit_code':p.returncode,'stdout':p.stdout,'stderr':p.stderr,'seconds':time.time()-t,'profile':meta},indent=2));sys.exit(p.returncode)
