"""Focused supplier-model and digital-interface checks, complementing full-board decks."""
from pathlib import Path
import json,re,importlib.util
ROOT=Path(__file__).resolve().parents[2];P=ROOT/'hardware/simulation/ltspice';T=P/'tests'
spec=importlib.util.spec_from_file_location('full',ROOT/'hardware/tools/build_full_card_spice.py')
b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
sections={}
for chunk in re.split(r'(?=^\* [A-Z]+\d+:)',(P/'board_fast.inc').read_text(),flags=re.M):
 m=re.match(r'\* ([A-Z]+\d+):',chunk)
 if m:sections[m[1]]=chunk
refs='C40 C41 C42 C47 C48 C49 C50 R10 R11 R12 R13 R14 R15 R16 R76 R77 R78 R79 R109 R110 R111 R112 U12 U13 U14'.split()
for freq in [200000,2000000]:
 for amp in [.25,1.0]:
  name=f'vendor_rf_{freq}_{str(amp).replace(".","p")}'
  s='* Actual J1 RF analog passives + TI OPA810 and TLV3501 proxy for TLV3502 halves\n.include ../models/OPA810_LT.lib\n.include ../models/TLV3501_LT.lib\n'
  s+=''.join(sections[r] for r in refs)
  s+='V5 V5 0 5\nV3 V3V3 0 3.3\nVREF HW_REF2V5 0 2.5\nVDHI DAC_J1_HI 0 2.49996\nVDLO DAC_J1_LO 0 0\n'
  s+=f'VENV env 0 {b.pulse(10e-6,35e-6,amp,rise=1e-9)}\nBRF RF_J1 0 V=V(env)*sin(2*pi*{freq}*time)\n'
  s+=f'.ic V({b.N("C40",2)})=1.25 V(VBIAS_RF)=1.25 V(RF_SENSE_BIASED)=1.25 V(RF_BUF)=1.25 V(RF_CMP)=1.25 V(V_OV_HI)=1.387 V(V_OV_LO)=1.113 V(V_DET_HI)=1.279 V(V_DET_LO)=1.221\n'
  s+='.tran 0 40u 0 2n uic\n.options threads=1 method=gear plotwinsize=0\n'
  hi=b.N('U13',7);lo=b.N('U13',6)
  s+=f'.save V(RF_J1) V(RF_CMP) V(V_OV_HI) V(V_OV_LO) V({hi}) V({lo})\n.meas tran high_peak MAX V({hi}) FROM=12u TO=30u\n.meas tran low_peak MAX V({lo}) FROM=12u TO=30u\n.meas tran sense_peak MAX V(RF_CMP) FROM=12u TO=30u\n.end\n'
  (T/(name+'.cir')).write_text(s)
# SPI receiver verification is functional protocol testing, not a supplier timing model.
s='* Both functional DAC serial receivers, explicit 4us SPI bit timing\n'+b.shared+'.param WARM=0 SLOW=1\n.include ../models/functional.lib\n'
s+='V5 V5 0 5\nV3 V3V3 0 3.3\nVR REF 0 2.5\nVLD LDAC 0 0\n'
s+='XQUAD refq o0 o1 o2 o3 0 V5 V3V3 0 V3V3 LDAC DAC_CS_N SPI2_SCK SPI2_MOSI sdout V3V3 0 SIM_DAC80504\n'
s+='XAVGB V3V3 DAC_AVG_CS_N SPI2_SCK SPI2_MOSI LDAC REF 0 avg_b SIM_MCP4921\n'
s+='XAVG V3V3 DAC_AVG_CS_N SPI2_SCK SPI2_MOSI LDAC REF 0 avg SIM_MCP4921\n'+b.transactions(.001)+'\n'
s+='.tran 0 3m 0 100n uic\n.options threads=1 plotwinsize=0\n.save V(o0) V(o1) V(o2) V(o3) V(avg) V(avg_b) V(SPI2_SCK) V(SPI2_MOSI) V(DAC_CS_N) V(DAC_AVG_CS_N)\n'
for n in ['o0','o1','o2','o3','avg','avg_b']:s+=f'.meas tran {n}_end FIND V({n}) AT=3m\n'
(T/'spi_receivers.cir').write_text(s+'.end\n')
# All eight channels of the functional MCP3208 acquisition front end.
s='* MCP3208 functional acquisition and quantization; master stimulus is explicit\n'+b.shared+'.param WARM=0 SLOW=1\n.include ../models/functional.lib\nVDD vdd 0 3.3\nVREF vref 0 3\nVCS cs 0 0\nVDIN din 0 0\nVSCK sck 0 0\nVAC ADC_ACQ 0 1\nVBIT ADC_BIT 0 11\n'
for ch in range(8):s+=f'VC{ch} c{ch} 0 {(.15+.3*ch):.3f}\n'
pts=[(0,0)]
for ch in range(1,8):pts +=[(ch*.0001-1e-9,ch-1),(ch*.0001,ch)]
s+='VSEL ADC_SELECT 0 '+b.pwl(pts)+'\nXADC c0 c1 c2 c3 c4 c5 c6 c7 0 cs din dout sck 0 vref vdd SIM_ADC\n.tran 0 .0008 0 100n uic\n.options threads=1 plotwinsize=0\n.save V(ADC_SELECT) V(XADC:hold) V(XADC:code) V(dout)\n'
for ch in range(8):s+=f'.meas tran ch{ch}_code FIND V(XADC:code) AT={(ch+.9)*.0001:.8f}\n'
(T/'adc_acquisition.cir').write_text(s+'.end\n')
print('Created 4 RF vendor-model fixtures, SPI receivers, and 8-channel ADC fixture.')
s='* Isolated actual R140/C128 nominal and specified R/C corners; no device-leakage claim\nVIN in 0 PULSE(0 1 .01 1n 1n 40 100)\n'
for name,rf,cf in [('nom',1,1),('min',.998,.95),('max',1.002,1.05)]:
 s+=f'R{name} in out_{name} {1e6*rf:.12g}\nC{name} out_{name} 0 {10e-6*cf:.12g}\n.meas tran tau_{name} TRIG V(in) VAL=.5 RISE=1 TARG V(out_{name}) VAL=.6321205588 RISE=1\n'
s+='.tran 0 35 0 1m uic\n.options threads=1 plotwinsize=0\n.save V(in) V(out_nom) V(out_min) V(out_max)\n.end\n'
(T/'mean_rc_corners.cir').write_text(s)
