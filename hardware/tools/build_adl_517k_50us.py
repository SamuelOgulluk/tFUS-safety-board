from pathlib import Path
import json,hashlib,xml.etree.ElementTree as E
R=Path('.');O=R/'hardware/simulation/ltspice/adl5511_517k_50us';O.mkdir(exist_ok=True)
x=E.parse('output/standard_resistors_20261030/netlist.xml').getroot();parts={p.get('ref'):p.findtext('value') for p in x.findall('./components/comp')}
for ref,val in {'R6':'75','C18':'100nF','C19':'1nF','C26':'4.7nF','C24':'8.2nF','C22':'22nF','R1':'10k','R8':'20k','C3':'100pF','R40':'100','C66':'1nF','R11':'8.87k','R12':'2.2k','C40':'100nF'}.items():assert parts[ref]==val,(ref,parts[ref])
base='''* Reduced-order ADL5511 filter coherence test - NOT a manufacturer macromodel.
* Physical J1 coupling/load + independent FLT1/2/3 response + ideal square/RC/sqrt.
* FLT1/2/3 are NOT asserted to form the real internal RMS algorithm.
.param FREQ=517k VINC_RMS=.3 T0=100u WIDTH=50u PHASE=0 CSCALE=1 MAXSTEP=10n PERIOD=1
.param VPK={sqrt(2)*VINC_RMS}
Bgate gate 0 V=if(time<T0,0,if(mod(time-T0,PERIOD)<WIDTH,1,0))
Bsrc src 0 V=2*VPK*sin(2*pi*FREQ*(time-T0)+PHASE*pi/180)*V(gate)
Rsource src j1 50
R6 j1 0 75
C18 j1 rfin 100n
R_ADL_INPUT rfin 0 250
C40 j1 fast_top 100n
R11 fast_top fast_mid 8.87k
R12 fast_mid 0 2.2k
* FLT1 monitor only: low-pass input/reference branch, no invented RMS feedback.
R_FLT1 rfin flt1 10k
C_FLT1 flt1 0 {1.005n*CSCALE}
* Input loading from FLT1 path is an uncertain internal detail: use a sensing buffer.
* Therefore the RC branch above is driven below through an ideal input copy instead.
* RMS reference: first-order filtering of instantaneous square, then square root.
Bsq squared 0 V=V(rfin)*V(rfin)
R_FLT4 squared ms 400
C_FLT4 ms 0 {22.02n*CSCALE}
Brms rms_eq 0 V=sqrt(max(V(ms),0))
* Nominal output mapping is illustrative, NOT a calibrated 517 kHz gain/offset.
Braw vrms_raw 0 V=1.9*V(rms_eq)+.023
Rout vrms_raw vrms_out 100
Rsh vrms_out 0 10k
* Installed RMS measurement divider/buffer/ADC RC.
R1 vrms_out analog1 10k
R8 analog1 0 20k
C3 analog1 0 100p
Bbuffer buf 0 V=V(analog1)
R40 buf adc_ch0 100
C66 adc_ch0 0 1n
* Diagnostic envelope branch; not cascaded into ideal RMS estimator.
Babs abs_rf 0 V=abs(V(rfin))
R_FLT2 abs_rf flt2 400
C_FLT2 flt2 0 {4.7004n*CSCALE}
R_FLT3 flt2 flt3 250
C_FLT3 flt3 0 {8.2008n*CSCALE}
.options plotwinsize=0 reltol=.0001 abstol=1n numdgt=10
.tran 0 {T0+WIDTH+300u} 0 {MAXSTEP}
.save V(gate) V(j1) V(rfin) V(rms_eq) V(ms) V(vrms_out) V(adc_ch0) V(flt1) V(flt2) V(flt3)
.end
'''
# Keep diagnostic internal branches from inventing an additional RF input load.
base=base.replace('R_FLT1 rfin flt1 10k','B_sense sense_rf 0 V=V(rfin)\nR_FLT1 sense_rf flt1 10k')
base=base.replace('* Input loading from FLT1 path is an uncertain internal detail: use a sensing buffer.\n* Therefore the RC branch above is driven below through an ideal input copy instead.\n','')
cases=[]
for width in [10,50,100,200,1000]:cases.append(dict(name=f'pulse_{width}us',width_us=width,phase=0,cscale=1,maxstep_ns=10,period_us=1e6))
for phase in [90,180,270]:cases.append(dict(name=f'pulse_50us_phase{phase}',width_us=50,phase=phase,cscale=1,maxstep_ns=10,period_us=1e6))
for c in [.95,1.05]:cases.append(dict(name='pulse_50us_caps_'+str(c).replace('.','p'),width_us=50,phase=0,cscale=c,maxstep_ns=10,period_us=1e6))
cases.append(dict(name='pulse_50us_fine_step',width_us=50,phase=0,cscale=1,maxstep_ns=5,period_us=1e6))
# A 50% duty cycle train to expose the distinction between on-pulse RMS and time mean.
cases.append(dict(name='train_50us_100us',width_us=50,phase=0,cscale=1,maxstep_ns=10,period_us=100))
for c in cases:
 text=base.replace('WIDTH=50u PHASE=0 CSCALE=1 MAXSTEP=10n PERIOD=1',f"WIDTH={c['width_us']}u PHASE={c['phase']} CSCALE={c['cscale']} MAXSTEP={c['maxstep_ns']}n PERIOD={c['period_us']}u")
 if c['name'].startswith('train'):text=text.replace('{T0+WIDTH+300u}','{T0+1200u}')
 (O/(c['name']+'.net')).write_text(text,encoding='ascii')
(O/'cases.json').write_text(json.dumps(cases,indent=2)+'\n',encoding='utf8')
(O/'source.json').write_text(json.dumps({'schematic_netlist':'output/standard_resistors_20261030/netlist.xml','sha256':hashlib.sha256(Path('output/standard_resistors_20261030/netlist.xml').read_bytes()).hexdigest(),'parts':parts,'model':'reduced square-lowpass-sqrt, NOT vendor validated','vendor_model_found':False,'freq_hz':517000,'matched_equivalent_input_Vrms':.3},indent=2),encoding='utf8')
print('Prepared',len(cases),'native LTspice decks.')
