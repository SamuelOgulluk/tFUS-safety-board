import sys, subprocess, re
sys.path.insert(0,'hardware/tools'); from _lt import run_ltspice
D='hardware/simulation/ltspice/carte_integrale_20261130/'
crit={'RF_J1','RF_J2','RF_CMP','RF2_CMP','RF_AMP_IN','Net__D4_A1','RF_SENSE_BIASED','RF2_SENSE_BIASED','VBIAS_RF','RF_BUF','RF2_BUF','V_OV_HI','V_OV_LO','V_OV2_HI','V_OV2_LO','SER_G','SER_SRC','SHT_G','SHT_SRC','DUM_G','DUM_SRC','TXgateIn','TXgateOut','TOMCO_GATE_DRV','Blanking','OV_TRIP','OV1_TRIP','OV2_TRIP','TRX_CUT_OK','SER_ON_FB_N','SHT_ON_FB_N','RF_PRESENT','Net__U8_RFIN','Net__U9_RFIN','Analog1','Analog2','HW_RF_ACTIVITY'}
lines=[l for l in open(D+'parasitics.inc').read().splitlines() if l.startswith('C')]
sel=[]
for l in lines:
    n,a,b,v=l.split()
    if a in crit or b in crit: sel.append(l)
print(len(sel),'of',len(lines),'caps kept',flush=True)
open(D+'par_crit.inc','w').write('\n'.join(sel)+'\n')
subprocess.run([sys.executable,'hardware/tools/build_integrale_bench_20261130.py','--real-startup','--tend','6e-3','--kick0','1','--tmax','5e-6','--nostar','--parfile','par_crit.inc'],capture_output=True)
print(run_ltspice(D+'bench_nominal_400k.net',240))
