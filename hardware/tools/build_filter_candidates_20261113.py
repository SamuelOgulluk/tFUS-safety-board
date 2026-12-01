"""Finite filter tradeoff study: reject a filter that hides real RF overlimits."""
from pathlib import Path
import json,math,sys,re
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'hardware/tools'))
import sim_robustesse_20261106 as F
O=ROOT/'hardware/simulation/ltspice/filter_candidates_20261113';O.mkdir(exist_ok=True)
cases=[]
for added in (0,22e-12,47e-12,100e-12):
    for freq in (517e3,2e6):
        for mode in ('normal','pulse_50mV_20ns','overlimit_105pct'):
            for ceiling,g in ((100,0),(.1,1)):
                t=F.thresholds(ceiling,g)
                assert t['ok']
                cases.append(dict(added_c=added,f=freq,mode=mode,ceiling=ceiling,g=g,
                                  hi=t['vdac_h'],lo=t['vdac_l'],fraction=1.05 if mode.startswith('overlimit') else .8,
                                  pulse=.05 if mode.startswith('pulse') else 0))
def table(name,vals):return '.param '+name+'=table(k,'+','.join(f'{i},{v:.12g}' for i,v in enumerate(vals))+')'
params='\n'.join(table(name,[c[key] for c in cases]) for name,key in [('f','f'),('plim','ceiling'),('g','g'),('vdh','hi'),('vdl','lo'),('frac','fraction'),('vn','pulse')])
params+='\n'+table('cc',[12e-12+c['added_c'] for c in cases])
# Terminal voltage is an explicit calibrated-source hypothesis. ADL's nominal 250-ohm input is included.
rload=1/(1/75+1/250+1/12490)
src=f'{1+50/rload:.12g}*.1*sqrt(plim*frac)*sin(2*pi*f*time+2*pi*(.25-12u*f))'
d=F.deck('Filter candidates: preserve overload detection',src,20e-6,ccmp='{cc}')
d=d.replace('VSEL SEL 0 0.0','VSEL SEL 0 {3.3*g}')
d=d.replace('VDH DAC_HI 0 0.0','VDH DAC_HI 0 {vdh}').replace('VDL DAC_LO 0 0.0','VDL DAC_LO 0 {vdl}')
d=d.replace('R6 RF_J1 0 75.0','R6 RF_J1 0 75.0\nRADL RF_J1 0 250')
d=d.replace('CADCH ADCH 0 20p','CADCH ADCH 0 100n').replace('CADCL ADCL 0 20p','CADCL ADCL 0 100n')
d=d.replace('R10 RF_BUF RF_CMP 560.0','VNOISE rf_noise RF_BUF PULSE(0 {vn} 12u 1n 1n 20n 1)\nR10 rf_noise RF_CMP 560')
# Isolate the filter decision from the upstream OPA model: drive RF_BUF with a known
# amplitude under the existing example calibration. The supplier comparator model remains.
d=d.replace('XU12 RF_SENSE_BIASED NINV RF_BUF V5 0 OPA810_OPA810',
    'BKNOWN RF_BUF 0 V=1.25+if(g==0,.0800,.805)*sqrt(plim*frac)*sin(2*pi*f*time+2*pi*(.25-12u*f))\nRNI NINV 0 1T')
d=d.replace('.end\n',f'''.step param k 0 {len(cases)-1} 1
{params}
.meas tran event MAX V(outa) FROM 8u TO 20u
.meas tran event_low MAX V(outb) FROM 8u TO 20u
.end
''')
(O/'filters_focused.net').write_text(d,encoding='ascii');(O/'cases.json').write_text(json.dumps(cases,indent=2))
(O/'assumptions.json').write_text(json.dumps({'terminal_v_per_sqrt_w':.1,'adl_input_ohms':250,'cmp_total_parasitics_f':12e-12,
  'injection':'before R10; interference directly at the comparator input is not covered',
  'qualification':False,'adc_readback_caps_f':100e-9,
  'scope':'R10/input capacitance/supplier comparator only; known RF_BUF amplitude substitutes upstream OPA to isolate the filter decision'},indent=2))
print('Prepared',len(cases),'filter candidates; source/readback bench assumptions corrected')
