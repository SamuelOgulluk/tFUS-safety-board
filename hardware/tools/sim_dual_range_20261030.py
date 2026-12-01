from pathlib import Path
import json, math
R=Path.cwd();S=R/'hardware/simulation/ltspice/dual_range_20261030';S.mkdir(exist_ok=True)
cases=[]
# TI OPA810 model retained locally from earlier work; switches are Ron/Coff approximations, not a vendor TMUX model.
for f in [200e3,517e3,2e6]:
 for gain,powers in [(0,[1,100]),(1,[.01,1,100])]:
  for power in powers:
   name=f'f{int(f)}_g{gain}_p{power:g}'.replace('.','p')+'_r560_v3';peak=math.sqrt(2*50*power)*.01
   # Thevenin factor 2 makes peak the delivered amplitude into a matched 50-ohm load.
   net=f'''* Two-range J1: {power:g} W main-line, -40 dB nominal coupler, {f:g} Hz
.include ../models/OPA810_LT.lib
.include ../models/TLV3501_LT.lib
.param F={f} A={2*peak} GG={gain}
V5 v5 0 5
Vref ref 0 2.5
R13 ref bias 10k
R14 bias 0 10k
C41 bias 0 100n
C42 bias 0 1u
Vrf source 0 SINE(0 {{A}} {{F}} 10u)
Rsource source j1 50
R6 j1 0 75
C18 j1 rms_in 100n
R_ADL rms_in 0 250
C40 j1 acin 100n
R11 acin plus 2.49k
R12 plus bias 10k
Xopa plus minus obuf v5 0 OPA810_OPA810
R154 obuf minus 9.09k
R155 minus swd 1k
Rswitch_a swd bias {{if(GG,2,1e12)}}
Rswitch_b swd obuf {{if(GG,1e12,2)}}
Cswitch_d swd 0 20p
Cswitch_a bias 0 10p
Cswitch_b obuf 0 10p
Cinput plus 0 3p
Cfeedback minus 0 3p
R10 obuf cmp 560
Cload cmp 0 25p
Rload cmp 0 100Meg
V3 v3 0 3.3
.param LIM={{if(GG,0.86*sqrt(0.02),0.0856*sqrt(50))}}
Vhi hi 0 {{1.25+LIM}}
Vlo lo 0 {{1.25-LIM}}
Xhi cmp hi 0 v3 0 ohi TLV3501_TLV3501
Xlo lo cmp 0 v3 0 olo TLV3501_TLV3501
Bfault fault 0 V=max(V(ohi),V(olo))
.tran 0 100u 0 5n
.options method=gear plotwinsize=0
.meas TRAN out_hi MAX V(cmp) FROM 80u TO 100u
.meas TRAN out_lo MIN V(cmp) FROM 80u TO 100u
.meas TRAN in_hi MAX V(j1) FROM 80u TO 100u
.meas TRAN in_lo MIN V(j1) FROM 80u TO 100u
.meas TRAN bias_hi MAX V(bias) FROM 80u TO 100u
.meas TRAN bias_lo MIN V(bias) FROM 80u TO 100u
.meas TRAN trip_peak MAX V(fault) FROM 80u TO 100u
.meas TRAN final FIND V(cmp) AT=100u
.end
'''
   (S/(name+'.net')).write_text(net,encoding='ascii');cases.append({'name':name,'frequency_Hz':f,'low_range':bool(gain),'power_W':power})
(S/'cases.json').write_text(json.dumps(cases,indent=2))
print('Created',len(cases),'TI OPA810 test cases')

# Shortest requested burst and upper-level coupling margin. Keep all cases reproducible.
for gain,power in [(1,.01),(0,100),(1,100)]:
 base=next(c for c in cases if c['frequency_Hz']==517e3 and c['low_range']==bool(gain) and c['power_W']==power)
 c=dict(base,name=base['name']+'_burst50',burst_duration_us=50)
 net=(S/(base['name']+'.net')).read_text().replace('Vrf source 0 SINE','Vrf generator 0 SINE').replace('Rsource source j1 50','Bburst source 0 V=if(time<60u,V(generator),0)\nRsource source j1 50').replace('FROM 80u TO 100u','FROM 55u TO 60u')
 (S/(c['name']+'.net')).write_text(net,encoding='ascii');cases.append(c)
for gain,power in [(0,100),(1,1)]:
 base=next(c for c in cases if c['frequency_Hz']==517e3 and c['low_range']==bool(gain) and c['power_W']==power)
 c=dict(base,name=base['name']+'_coupling_plus1p5dB',coupling_error_dB=1.5)
 net=(S/(base['name']+'.net')).read_text().replace('SINE(0 {A}', 'SINE(0 {A*1.188502227}')
 (S/(c['name']+'.net')).write_text(net,encoding='ascii');cases.append(c)
(S/'cases.json').write_text(json.dumps(cases,indent=2))
print('Total cases including pulses and coupling margin:',len(cases))
