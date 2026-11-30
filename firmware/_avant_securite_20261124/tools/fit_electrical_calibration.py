"""Fit independent J1/J2, low/high-range bench data without qualifying a profile.
Input volts are measured at the comparator input, relative to measured RF bias.
No acoustic constants, clinical permissions or safety thresholds are approved here.
"""
from pathlib import Path
import argparse,csv,json,math,hashlib
import numpy as np
FIELDS=['channel','range','frequency_hz','power_w','fast_peak_v','rms_mv','fast_uncertainty_v','rms_uncertainty_mv']
def fit(rows,base,threshold_error_v):
    if not math.isfinite(threshold_error_v) or threshold_error_v<=0:raise ValueError('A positive evidenced threshold error bound is required')
    if len(rows)<16:raise ValueError('Need >=4 distinct powers for each of J1/J2 and range 0/1')
    groups={}
    for row in rows:
        j=int(row['channel']);g=int(row['range']);f=int(row['frequency_hz'])
        if j not in (1,2) or g not in (0,1):raise ValueError('channel=1/2, range=0/1')
        vals=[float(row[k]) for k in FIELDS[3:]]
        if not all(math.isfinite(v) for v in vals) or any(v<=0 for v in vals):raise ValueError('Positive finite measurements and uncertainty bounds required')
        if f!=base['frequency_hz']:raise ValueError('Profile and every measurement must use the same frequency')
        groups.setdefault((j,g),[]).append(vals)
    if set(groups)!={(1,0),(1,1),(2,0),(2,1)}:raise ValueError('All four channel/range groups required')
    c=json.loads(json.dumps(base));summaries=[]
    for (j,g),points in sorted(groups.items()):
        if len({v[0] for v in points})<4:raise ValueError('Need four distinct measured powers per group')
        data=np.asarray(sorted(points));x=np.sqrt(data[:,0]);peaks=data[:,1];unc=data[:,3]
        if np.any(np.diff(peaks)<=0):raise ValueError('Non-monotonic fast measurements')
        lower=np.min((peaks-unc)/x);upper=np.max((peaks+unc)/x)
        if lower<=0:raise ValueError('Uncertainty exceeds signal; unusable calibration')
        c['fast_min_v_sqrtw'][j-1][g]=float(lower)
        summaries.append({'channel':j,'range':g,'measured_power_span_w':[float(data[0,0]),float(data[-1,0])],
            'gain_lower_v_sqrtw':float(lower),'gain_upper_v_sqrtw':float(upper),
            'scope':'Envelope of measured points only; interpolation, temperature and pulse validation still required'})
    for j in (1,2):
        data=np.asarray(groups[j,0]+groups[j,1]);x=np.sqrt(data[:,0]);y=data[:,2]
        a,b=np.linalg.lstsq(np.column_stack((x,np.ones(len(x)))),y,rcond=None)[0]
        if a<=0 or b<0:raise ValueError('Nonphysical RMS fit')
        c['rms_a_mv_sqrtw'][j-1]=float(a);c['rms_b_mv'][j-1]=float(b)
        c['rms_error_mv'][j-1]=float(np.max(np.abs(y-(a*x+b))+data[:,4]))
        c['fast_error_v'][j-1]=threshold_error_v
    # Electrical measurements alone cannot mark the profile production-usable.
    c['qualified']=False;c['qualification']={k:False for k in c['qualification']}
    c['calibration_id']='ELECTRICAL-CANDIDATE-UNQUALIFIED'
    c['notes']='Electrical bench fit only. Sampled bounds do not certify interpolation, temperature, acoustic constants, pulses or stop latency. Production use remains rejected.'
    return c,summaries
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--template',type=Path);ap.add_argument('--measurements',type=Path);ap.add_argument('--threshold-error-v',type=float)
    ap.add_argument('--base',type=Path,default=Path(__file__).resolve().parents[1]/'profiles/bench_example.json');ap.add_argument('--output',type=Path)
    a=ap.parse_args()
    if a.template:
        with a.template.open('w',newline='') as f:csv.writer(f).writerow(FIELDS)
    else:
        if not a.measurements or not a.output or a.threshold_error_v is None:ap.error('Need --measurements --threshold-error-v --output')
        rows=list(csv.DictReader(a.measurements.open(encoding='utf-8-sig')));c,summary=fit(rows,json.loads(a.base.read_text()),a.threshold_error_v)
        sha=hashlib.sha256(a.measurements.read_bytes()).hexdigest();c['id']=int(sha[:8],16) or 1
        a.output.write_text(json.dumps(c,indent=2));a.output.with_suffix('.evidence.json').write_text(json.dumps({'measurement_sha256':sha,'groups':summary,'qualified':False},indent=2))
