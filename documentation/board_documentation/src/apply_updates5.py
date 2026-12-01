p = 'hardware/simulation/simulations_20261124/run_tolerances.py'
t = open(p, encoding='utf8').read()
reps = [
    ("v33 = 3.3 * U(.98, 1.02)\n    u44", "v33 = 3.3 * U(.94, 1.06)\n    u44"),
    ('"Regulators: U80 6.5 V +-3 % (assumption, module datasheet to confirm); U7 feedback voltage 1.228 to 1.252 V (datasheet); U1 3.3 V +-2 % (assumption); Nucleo ADC reference corrected by VREFINT (+-0.5 %).",',
     '"Regulators (datasheets): TSR 0.5-2465 output +-3 %; U7 feedback voltage 1.228 to 1.252 V; UA78M33 3.2 to 3.4 V at 25 C and 3.1 to 3.5 V over temperature (+-6 %, used here); Nucleo ADC reference corrected by VREFINT (+-0.5 %).",'),
    ('"Isolated gate driver + MOSFET response (STGAP2SCM + IPA60R360P7 with 4.7 ohm): 40 to 120 ns, independent for each switch (assumption; nominal 75 ns in the 12 Nov LTspice run).",',
     '"Isolated gate driver + MOSFET response: STGAP2S propagation 50 to 90 ns (datasheet, measured at VDD = 5 V) plus 10 to 40 ns for the MOSFET gate (assumption); 60 to 130 ns in total, independent for each switch.",'),
    ("drv_s, drv_h, drv_d = U(40, 120) * 1e-9, U(40, 120) * 1e-9, U(40, 120) * 1e-9", "drv_s, drv_h, drv_d = U(60, 130) * 1e-9, U(60, 130) * 1e-9, U(60, 130) * 1e-9"),
]
for a, b in reps:
    if a not in t:
        print('NOT FOUND', a[:60])
    t = t.replace(a, b)
open(p, 'w', encoding='utf8').write(t)

p = 'documentation/board_documentation/src/gen_sim_tex.py'
t = open(p, encoding='utf8').read()
add = r"""           ['DAC80504 (U17)', 'TUE $\\pm$0.05\\,\\% typ., $\\pm$0.1\\,\\% max FSR; offset $\\pm$1.5 mV max; internal reference 2.495--2.505 V'],
           ['TRACO TSR 0.5-2465 (U80)', 'Input 8--32 V; output 6.5 V $\\pm$3\\,\\%; continuous short-circuit protection with automatic recovery; ripple 30 mVpp; no minimum load; maximum output capacitance 220 $\\mu$F'],
           ['UA78M33 (U1)', 'Output 3.2--3.4 V at 25 \\textdegree C, 3.1--3.5 V over temperature; minimum input 5.3 V; dropout 2.0 V; short-circuit current 300--400 mA'],
           ['LTC6993-2 (U46)', 'Rising-edge, retriggerable; $t_{OUT}=N_{DIV}\\,R_{SET}/50\\,\\mathrm{k\\Omega}\\times1\\,\\mu$s; $N_{DIV}=1$ with DIV on GND: 9.98 $\\mu$s $\\pm$6\\,\\%; pinout of the TSOT-23 matches the schematic'],
           ['ADL5511 (U8, U9)', 'Supply 4.75--5.25 V; ENBL $\\geq$ 3.6 V; range $-29$ to +17 dBm; FLT1/2/3/4 equations confirm the capacitors chosen for a 517 kHz carrier (corners 16, 85, 78 and 18 kHz)'],
           ['STGAP2S (U86, U89, U99)', 'Variant with single output and Miller clamp; VDD 3.1--5.5 V; VH 9.6--26 V, UVLO on 9.1 V typ.; propagation 50/75/90 ns at VDD = 5 V; standby only if IN+ and IN$-$ are both high (IN$-$ is grounded here)'],
           ['RECOM R05P215S/P (U87, U90, U100)', '5 V to 15 V, 133 mA, unregulated: accuracy $\\pm$5\\,\\% at full load, load regulation 10\\,\\% typ. from 100 to 10\\,\\% load; no minimum load; 6.4 kVDC isolation; /P = continuous short-circuit protection']]
"""
a = r"""           ['DAC80504 (U17)', 'TUE $\\pm$0.05\\,\\% typ., $\\pm$0.1\\,\\% max FSR; offset $\\pm$1.5 mV max; internal reference 2.495--2.505 V']]
"""
if a not in t:
    print('NOT FOUND table end')
t = t.replace(a, add)
open(p, 'w', encoding='utf8').write(t)
print('ok')
