from pathlib import Path
import sys,json,numpy as np
sys.path.insert(0,'hardware/tools');from spice_raw import read
O=Path('hardware/simulation/ltspice/adl5511_517k_50us');cases=json.loads((O/'cases.json').read_text());cw=read(O/'pulse_1000us.raw')
def integ(t,v,a,b):
 tt=np.r_[a,t[(t>a)&(t<b)],b];yy=np.interp(tt,t,v);return float(np.trapezoid(yy,tt))
def mean(d,name,a,b):return integ(d['time'],d[name],a,b)/(b-a)
cw_true=np.sqrt(mean(cw,'v(rfin)',.001-50/517000,.001)) if False else np.sqrt(integ(cw['time'],cw['v(rfin)']**2,.001-50/517000,.001)/(50/517000))
base_adc=mean(cw,'v(adc_ch0)',.00007,.00009);cw_adc=mean(cw,'v(adc_ch0)',.001-50/517000,.001);adc_gain=(cw_adc-base_adc)/cw_true
rows=[]
for c in cases:
 d=read(O/(c['name']+'.raw'));t=d['time'];a=.0001;b=a+c['width_us']*1e-6
 if c['name'].startswith('train'):a=.0011;b=.00115
 true_energy=integ(t,d['v(rfin)']**2,a,b);true_rms=np.sqrt(true_energy/(b-a));est_adc=(d['v(adc_ch0)']-base_adc)/adc_gain
 row=dict(name=c['name'],width_us=c['width_us'],phase_deg=c['phase'],cscale=c['cscale'],input_true_burst_Vrms=true_rms,rms_model_mean_last_5us_V=mean(d,'v(rms_eq)',b-5e-6,b),adc_mean_last_5us_Vrms=integ(t,est_adc,b-5e-6,b)/5e-6,energy_filter_window_ratio=integ(t,d['v(ms)'],a,b)/true_energy,energy_filter_plus_tail_ratio=integ(t,d['v(ms)'],a,b+250e-6)/true_energy,energy_adc_window_ratio=integ(t,est_adc**2,a,b)/true_energy,energy_adc_plus_tail_ratio=integ(t,est_adc**2,a,b+250e-6)/true_energy)
 row['adc_last_5us_error_pct']=100*(row['adc_mean_last_5us_Vrms']/true_rms-1)
 if c['name'].startswith('train'):
  row['energy_filter_plus_tail_ratio']=None;row['energy_adc_plus_tail_ratio']=None
  enperiod=integ(t,d['v(rfin)']**2,a,a+100e-6)
  row['energy_filter_full_period_ratio']=integ(t,d['v(ms)'],a,a+100e-6)/enperiod
  row['energy_adc_full_period_ratio']=integ(t,est_adc**2,a,a+100e-6)/enperiod
 rows.append(row)
 print(json.dumps(row))
(O/'analysis.json').write_text(json.dumps({'cw_input_rms_V':cw_true,'adc_baseline_V':base_adc,'adc_calibration_gain_V_per_Vrms':adc_gain,'rows':rows},indent=2),encoding='utf8')
