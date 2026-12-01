from pathlib import Path
import sys,json,hashlib,time
from run_ltspice import run
R=Path(__file__).resolve().parents[2];P=R/'hardware/simulation/ltspice';O=R/'output/simplification_20261029'
cases=json.loads((P/'cases.json').read_text());source=hashlib.sha256((P/'source_netlist.xml').read_bytes()).hexdigest();results=[]
order=['nominal','watchdog_stuck','watchdog_fast','negative_loss','estop','cal_open','supply_uv','rf_j1','rf_j2','rf_below','rf_j1_200k','startup_no_ack','config_update','dac_update','ack_held_after_fault','software_reset_after_fault','rearm_after_fault','mean_cw','mean_cap_short','detector_stuck','mean_b_cap_short','detector_b_stuck','duty_1pct']
for name in order:
 f=P/'tests'/f'{name}.cir';old=P/'results'/f'{name}.json';meta=json.loads(old.read_text()) if old.exists() else {}
 if meta.get('completed') and meta.get('source_sha256')==source and meta.get('deck_sha256')==hashlib.sha256(f.read_bytes()).hexdigest():r=meta
 else:r=run(f,timeout=180)
 results.append(r);(O/'runs.json').write_text(json.dumps(results,indent=2)+'\n',encoding='utf8')
 print(json.dumps({'case':name,'completed':r['completed'],'seconds':r['seconds'],'reached':r.get('reached_time_s')}),flush=True)
 if not r['completed']:print(json.dumps(r),flush=True)
