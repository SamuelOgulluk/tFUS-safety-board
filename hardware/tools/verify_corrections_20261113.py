"""Regression checks for non-vacuous full-system tests and evidence-only tooling."""
from pathlib import Path
import json,re,sys,hashlib,importlib.util
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'hardware/tools'))
from spice_raw import read
from safety_budget_20261113 import evaluate,template
spec=importlib.util.spec_from_file_location('fitcal',ROOT/'firmware/stm32f401/tools/fit_electrical_calibration.py');fitcal=importlib.util.module_from_spec(spec);spec.loader.exec_module(fitcal)
checks=[]
def check(condition,name):
    if not condition:raise AssertionError(name)
    checks.append(name)
check(evaluate(template())['status']=='INCOMPLETE','missing current evidence cannot pass')
check(all(v is None for v in evaluate(template())['passes'].values()),'unknown currents do not display green per-rail results')
check(evaluate([{'references':'test','rail':'5V','maximum_a':.35,'evidence':'synthetic unit test'}])['status']=='OVER_BUDGET','upstream design margin rejects combined overload')
base=json.loads((ROOT/'firmware/stm32f401/profiles/bench_example.json').read_text())
rows=[]
for j in (1,2):
    for g in (0,1):
        for p in (.01,.04,.09,.16):
            rows.append(dict(channel=j,range=g,frequency_hz=517000,power_w=p,fast_peak_v=(.08 if g==0 else .8)*np.sqrt(p),rms_mv=90*np.sqrt(p)+15,fast_uncertainty_v=.0001,rms_uncertainty_mv=.2))
candidate,summary=fitcal.fit(rows,base,.015)
check(not candidate['qualified'] and not any(candidate['qualification'].values()),'electrical fit never qualifies acoustic or production use')
check(len(summary)==4 and candidate['fast_min_v_sqrtw'][1][1]<.8,'independent channel/range measured lower envelopes')
for bad in (rows[:-4],[dict(r,frequency_hz=500000) for r in rows],[dict(r,fast_uncertainty_v=2) for r in rows]):
    try:fitcal.fit(bad,base,.015)
    except ValueError:checks.append('reject incomplete/frequency-mismatched/unresolvable measurements')
    else:raise AssertionError('bad measurements accepted')
P=ROOT/'hardware/simulation/ltspice/carte_fonctionnelle'
# The final feedback campaign supersedes the earlier nine-case results. Its first
# nine scenarios preserve the same stimuli and include the current hardware/model fixes.
RUN=ROOT/'hardware/simulation/ltspice/feedback_fix_20261113'
log=(RUN/'feedback_checked.log').read_text()
check('Total elapsed time:' in log and 'tolerance relaxed' not in log.lower(),'full-system LTspice completes without relaxed tolerances')
d=read(RUN/'feedback_checked.raw');bounds=[0]+(np.flatnonzero(np.diff(d['time'])<0)+1).tolist()+[len(d['time'])]
check(len(bounds)-1==15,'all 15 step cases present; baseline checks use first nine')
report=[]
for k,(a,b) in enumerate(list(zip(bounds,bounds[1:]))[:9]):
    t=d['time'][a:b];gate=d['v(txgateout)'][a:b];arm=d['v(armed)'][a:b]
    idle=(t<.269);during=(t>=.271)&(t<=.273);after=(t>=.281)&(t<.282)
    check(max(gate[idle])<.8,f'case {k}: no gate permission during startup')
    if k==1:check(min(gate[(t>=.271)&(t<=.281)])>4,f'case {k}: nominal remains enabled continuously; no vacuous all-off pass')
    if k in (0,3):check(max(gate[during])<.8,f'case {k}: missing manual arm or watchdog prevents emission')
    else:check(max(gate[during])>4,f'case {k}: fault starts from an enabled state')
    if k not in (1,):check(max(gate[after])<.8,f'case {k}: no automatic rearm after fault with button held')
    report.append({'case':k,'name':json.loads((P/'system_cases.json').read_text())[k],'gate_before_fault_max_v':float(max(gate[during])),'gate_after_fault_max_v':float(max(gate[after]))})
check('XU97 P1 P2 P5 P4 P5 P3 SIM_AND3' in (P/'parts.lib').read_text(),'two-input AND unused model input tied high')
sources=json.loads((ROOT/'hardware/simulation/ltspice/carte_actuelle/manifest.json').read_text())['schematics']
check(all(hashlib.sha256((ROOT/'hardware/board_safety'/name).read_bytes()).hexdigest()==sha for name,sha in sources.items()),'simulation source manifest matches current hardware')
O=ROOT/'output/corrections_20261113';O.mkdir(exist_ok=True)
(O/'verification.json').write_text(json.dumps({'checks_passed':len(checks),'checks':checks,'system_cases':report,'functional_macros_not_vendor_qualification':True},indent=2))
print('PASS',len(checks),'checks; nine full-system functional cases, including continuously-on nominal control')
