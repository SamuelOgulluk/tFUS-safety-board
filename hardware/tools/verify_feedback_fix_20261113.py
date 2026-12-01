"""Verify changed hardware, completed simulations and explicitly uncovered failures."""
from pathlib import Path
import json,re,hashlib,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'hardware/tools'))
from spice_raw import read
O=ROOT/'output/hardware_fix_20261113';P=ROOT/'hardware/simulation/ltspice/feedback_fix_20261113'
checks=[]
def check(ok,name):
    if not ok:raise AssertionError(name)
    checks.append(name)
def text(p):
    b=p.read_bytes();return b.decode('utf-16le' if b[1:2]==b'\0' else 'utf8',errors='replace')
def measures(p):
    s=text(p);out={}
    check('Total elapsed time:' in s,str(p.name)+' completed')
    check('tolerance relaxed' not in s.lower(),str(p.name)+' no relaxed tolerances')
    for block in re.split('Measurement: ',s)[1:]:
        out[block.splitlines()[0].strip()]=[float(m[2]) for m in re.finditer(r'(?m)^\s+(\d+)\s+([-+\d.eE]+)',block)]
    return out

import xml.etree.ElementTree as E
x=E.parse(O/'final_netlist.xml');values={c.get('ref'):c.findtext('value') for c in x.findall('./components/comp')}
for ref,val in {'U95':'74LVC1G86','U96':'74LVC1G86','R176':'10k','R180':'10k','R188':'10k'}.items():check(values[ref]==val,'populated value '+ref)
drc=json.loads((O/'drc_final.json').read_text(encoding='utf8'))
check(not any(drc.get(key) for key in ['violations','unconnected_items','schematic_parity']),'zero DRC, unrouted and schematic parity violations')
geo=json.loads((O/'pcb_geometry_verification.json').read_text())
check(geo['unchanged_geometry_and_copper'],'PCB placement/pad/track/via geometry unchanged')
erc=json.loads((O/'erc_final.json').read_text(encoding='utf8'))
issues=[v for s in erc['sheets'] for v in s['violations']]
check(len(issues)==3 and all(v['severity']=='warning' and v['type']=='ground_pin_not_ground' for v in issues),'only three isolated-ground ERC warnings')
pn={(p.get('ref'),p.get('pin')):n.get('name') for n in x.findall('./nets/net') for p in n.findall('node')}
for driver,conv,net in [('U86','U87','SER_SRC'),('U89','U90','SHT_SRC'),('U99','U100','DUM_SRC')]:
    check(pn[driver,'8']==pn[conv,'5']==net and net!='GND','preserved isolated ground '+driver)
m=measures(P/'feedback_checked.log');cases=json.loads((P/'cases.json').read_text())
check(all(len(v)==len(cases) for v in m.values()),'all 15 cases complete with delivered driver energy reflected and corrected converter primary power')
samples=[]
for filename,first,count in [('feedback_checked.raw',0,15)]:
    raw=read(P/filename);bounds=[0]+(np.flatnonzero(np.diff(raw['time'])<0)+1).tolist()+[len(raw['time'])]
    check(len(bounds)-1==(15 if first==0 else 6),'all raw step intervals present: '+filename)
    for j in range(count):samples.append((first+j,raw,bounds[j],bounds[j+1]))
rows=[]
for k,d,a,b in samples:
    t=d['time'][a:b];g=d['v(txgateout)'][a:b];arm=d['v(armed)'][a:b]
    check(max(g[t<.269])<.8,f'{k}: startup emission inhibited')
    on=(t>=.271)&(t<=.273);after=(t>=.281)&(t<.282)
    expected_on=k not in (0,3,9,10,11)
    check((min(g[on])>4) if expected_on else (max(g[on])<.8),f'{k}: pre-fault state is meaningful')
    if k in (1,13,14):check(min(g[after])>4,f'{k}: no unsupported immediate-fault-detection claim')
    else:check(max(g[after])<.8,f'{k}: fault/no-arm inhibits RF')
    if k==12:
        ix=np.flatnonzero((t>.274)&(g<.8));delay=float(t[ix[0]]-.274)
        check(delay<.001,'series supply loss cuts RF within 1 ms in functional model')
    else:delay=None
    if k not in (1,14):check(max(arm[(t>.290)&(t<.300)])<.8,f'{k}: no automatic rearm with held button')
    if k==14:check(min(arm[(t>.290)&(t<.300)])>2,'dummy loss remains unobserved; do not claim coverage')
    brief=(t>=.270)&(t<.271)
    emitted=np.flatnonzero(brief&(g>.8))
    attempt_duration=float(t[emitted[-1]]-t[emitted[0]]) if len(emitted) else 0.
    rows.append(dict(case=k,name=cases[k],gate_before_fault_min_v=float(min(g[on])),gate_after_fault_max_v=float(max(g[after])),cut_delay_s=delay,
      gate_during_attempt_max_v=float(max(g[brief])),
      gate_attempt_duration_s=attempt_duration,
      coverage='OPEN: no dummy feedback' if k==14 else 'PARTIAL: shunt loss detectable when ON is demanded, not while RF is enabled' if k==13 else 'PARTIAL: series loss becomes observable when RF is requested; measure the initial authorization interval' if k==9 else 'PASS within functional model'))
diag=read(P/'dummy_diagnostic.raw');dt=diag['time'];idle=(dt>.250)&(dt<.270);active=(dt>.271)&(dt<.281)
measures(P/'dummy_diagnostic.log')
check(max(abs((diag['v(dum_vh)']-diag['v(dum_src)'])[idle]))<1,'diagnostic confirms actual dummy isolated supply below 1 V')
check(max(abs((diag['v(dum_g)']-diag['v(dum_src)'])[idle]))<1,'diagnostic confirms actual dummy gate below 1 V')
check(min(diag['v(txgateout)'][active])>4,'dummy failure remains unobserved despite confirmed rail/gate failure')
result={'checks_passed':len(checks),'checks':checks,'cases':rows,'physical_qualification':False,
        'provenance':'all 15 cases from the final model revision; earlier confounded input-power results archived and excluded',
        'limitations':['no dummy gate feedback','feedback observes gate voltage, not drain-source conduction',
                       'isolated rail voltage is not independently supervised','real load/current/noise calibration remains required']}
(O/'feedback_verification.json').write_text(json.dumps(result,indent=2))
print('PASS',len(checks),'checks; 15 cases assessed, including 3 explicitly incomplete coverage cases')

f=ROOT/'hardware/simulation/ltspice/filter_candidates_20261113'
if (f/'filters_focused.log').exists() and 'Total elapsed time:' in text(f/'filters_focused.log'):
    mm=measures(f/'filters_focused.log');cc=json.loads((f/'cases.json').read_text())
    check(all(len(v)==len(cc) for v in mm.values()),'all 48 filter comparisons measured')
    rr=[dict(case=c,event=max(mm['event'][i],mm['event_low'][i])>2.5) for i,c in enumerate(cc)]
    summary=[]
    for added in sorted(set(c['added_c'] for c in cc)):
        subset=[r for r in rr if r['case']['added_c']==added]
        misses=[r['case'] for r in subset if r['case']['mode']=='overlimit_105pct' and not r['event']]
        nuisance=[r['case'] for r in subset if r['case']['mode']!='overlimit_105pct' and r['event']]
        summary.append(dict(added_c_f=added,missed_overlimit_cases=misses,nuisance_cases=nuisance,
                            accepted=False,reason='Rejected if any overlimit is hidden; otherwise still unqualified source/parasitic bounds'))
    (O/'filter_comparison.json').write_text(json.dumps({'rows':rr,'summary':summary,'hardware_filter_changed':False},indent=2))
    print('48 filter comparisons complete:',[(s['added_c_f'],len(s['missed_overlimit_cases']),len(s['nuisance_cases'])) for s in summary])
