from pathlib import Path
import json,re,sys,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from spice_raw import read
ROOT=Path(__file__).resolve().parents[2];P=ROOT/'hardware/simulation/ltspice/stress_20261113'
def measures(path):
    raw=path.read_bytes();s=raw.decode('utf-16le' if raw[:2]==b'L\0' else 'cp1252',errors='replace')
    out={}
    for b in re.split('Measurement: ',s)[1:]:
        out[b.splitlines()[0].strip()]=[float(m[2]) for m in re.finditer(r'(?m)^\s+(\d+)\s+([-+\d.eE]+)',b)]
    return out,'Total elapsed time:' in s,s
for suite in ('ht','ht_faults','rf_current','rf_pulses','power_smooth'):
    log=P/(suite+'.log')
    if not log.exists():continue
    out,done,s=measures(log)
    cases=json.loads((P/(suite+'_cases.json')).read_text())
    rows=[{'case_index':i,'case':c,'measures':{k:v[i] for k,v in out.items() if len(v)>i}} for i,c in enumerate(cases)]
    result={'completed':done,'cases_expected':len(cases),'cases_measured':min(map(len,out.values()),default=0),'rows':rows,'relaxed_tolerance_warnings':s.lower().count('tolerance relaxed')}
    (P/(suite+'_results.json')).write_text(json.dumps(result,indent=2))
    print(suite,done,'measurements',result['cases_measured'],{k:(min(v),max(v)) for k,v in out.items() if v})
    if suite=='ht' and out:print('ht_nominal_16',{k:max(v[:16]) for k,v in out.items() if v})
    if not done and (P/(suite+'.raw')).exists():
        try:
            d=read(P/(suite+'.raw'));print('partial',suite,'tlast',d['time'][-1],'steps',sum(np.diff(d['time'])<0)+1)
        except Exception as e:print(e)
