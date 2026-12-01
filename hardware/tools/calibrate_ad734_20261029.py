"""Nominal ADI macro check of the actual passive two-trim network."""
from pathlib import Path
import json,numpy as np
from run_ltspice import run
ROOT=Path(__file__).resolve().parents[2];T=ROOT/'hardware/simulation/ltspice/tests';O=ROOT/'output/redundancy_20261029'
history=[]
def evaluate(xy,z):
 p=T/'cal.cir'
 p.write_text(f"""* Actual trim network; ADI macro, nominal conditions
.include ../models/AD734.lib
.param PXY={xy:.12g} PZ={z:.12g}
VP vp 0 12
VN vn 0 -12
VR ref 0 2.5
VNB nb 0 -2.5
VIN vin 0 PWL(0 .023 30u .023 30.001u .373 70u .373 70.001u 1.023 120u 1.023)
RXY1 ref wx {{10k*PXY}}
RXY2 wx 0 {{10k*(1-PXY)}}
RXY3 wx nx 10k
RXY4 nx 0 332
RZ1 ref wz {{10k*PZ}}
RZ2 wz nb {{10k*(1-PZ)}}
RZ3 wz nz 10k
RZ4 nz 0 332
Xmult vin nx 0 0 0 vin nx vn dd prod prod nz er vp AD734
RLOAD prod 0 100k
.nodeset V(Xmult:U)=10
.tran 0 120u 0 100n
.options threads=1 method=gear plotwinsize=0
.save V(vin) V(nx) V(nz) V(prod)
.meas TRAN zero FIND V(prod) AT=20u
.meas TRAN low FIND V(prod) AT=60u
.meas TRAN high FIND V(prod) AT=110u
.end
""",encoding='ascii')
 r=run(p,45)
 if not r['completed']:raise RuntimeError(r)
 m=r['measurements'];v=np.array([m['zero'],m['low'],m['high']]);coef=np.linalg.solve(np.array([[0,0,1],[.35**2,.35,1],[1,1,1]]),v)
 row=dict(PXY=xy,PZ=z,coefficients=coef.tolist(),measurements=m);history.append(row);print(json.dumps(row),flush=True)
 return coef
x0=.60;x1=.92;z=.5;c0=evaluate(x0,z);c1=evaluate(x1,z)
for _ in range(4):
 x2=float(np.clip(x1-c1[1]*(x1-x0)/(c1[1]-c0[1]),.01,.99));c2=evaluate(x2,z);x0,x1,c0,c1=x1,x2,c1,c2
 if abs(c2[1])<2e-6:break
xy=x1;z0=.15;z1=.5;c0=evaluate(xy,z0);c1=evaluate(xy,z1)
for _ in range(4):
 z2=float(np.clip(z1-c1[2]*(z1-z0)/(c1[2]-c0[2]),.01,.99));c2=evaluate(xy,z2);z0,z1,c0,c1=z1,z2,c1,c2
 if abs(c2[2])<2e-6:break
final=evaluate(xy,z1)
result=dict(scope='ADI macro, nominal resistors and room-temperature supplies; not physical trim settings',history=history,final_coefficients=final.tolist(),linear_term_cancelled=bool(abs(final[1])<1e-5),zero_cancelled=bool(abs(final[2])<1e-5),physical_calibration_required=True)
(O/'ad734_trim_characterization.json').write_text(json.dumps(result,indent=2),encoding='utf8')
assert result['linear_term_cancelled'] and result['zero_cancelled'],result
