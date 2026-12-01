p = 'documentation/board_documentation/src/gen_sim_tex.py'
t = open(p, encoding='utf8').read()
a = t.index(r"a('\\begin{warning}The 5~V overvoltage")
b = t.index("# ---- rail monitor")
new5 = r"""m5 = R['supervisors']['+5 V']['eFuse OVLO']['margin_min_V'] * 1000; m5b = R['supervisors']['+5 V']['OV (U63)']['margin_min_V'] * 1000
a('With the datasheet accuracies (U7 feedback 1.228--1.252 V, TPS3702 $\\pm$0.9\\,\\%%, TPS25963x OVLO 1.17--1.22 V) the 5~V overvoltage protections keep a worst-case margin of %.0f~mV (eFuse U84 lockout) and %.0f~mV (window supervisor U63) above the regulator output on all boards: no change needed. An earlier run with assumed, wider accuracies had shown only 6~mV.\n' % (m5, m5b))

"""
t = t[:a] + new5 + t[b:]
t = t.replace(r"reference (0.2\\,\\%), DAC error (5~mV), comparator offset (6~mV)", r"reference (0.2\\,\\%), DAC error (2.5~mV), comparator offset (6.5~mV) and 6~mV hysteresis")
s = t.index("# ---- summary")
e = t.index("open('documentation/board_documentation/chapters/16_simulations.tex'")
summ = r"""# ---- summary
a(BS + 'section{Summary of the findings}')
a('''\\begin{tabular}{|c|L{5.2cm}|L{5cm}|L{3.2cm}|}
\\hline \\textbf{No.} & \\textbf{Finding} & \\textbf{Consequence} & \\textbf{Status}\\\\ \\hline
1 & Series switch could open after the shunt closes with C182 = 1.5~nF (asymmetric Schmitt thresholds) & Brief shunt closure while the series switch conducts, RF already off & Fixed: C182 = 1.0~nF; bench check\\\\ \\hline
2 & 5~V overvoltage margin: 54--58~mV with the datasheet accuracies & No nuisance trip expected & No change\\\\ \\hline
3 & Fast trip error $\\pm$2\\,\\% (high power) to $\\pm$7\\,\\% (low power) & Profile margins must cover it & Calibrate on the bench\\\\ \\hline
4 & 6.5~V eFuse limit 0.54--0.66~A, module rated 0.5~A & U80 is the real ceiling & Kept (R167 = 1.54~k$\\Omega$), measure the load\\\\ \\hline
5 & Decision chain: no single missing condition lets Blanking go high (4096 cases) & Logic verified & None\\\\ \\hline
6 & Rail monitor, watchdog, filters, LED currents: positive margins on all boards & No issue found & None\\\\ \\hline
\\end{tabular}
''')

a(BS + 'section{Datasheet values used}')
a('The following values were read in the manufacturer datasheets on 24 Nov 2026 and replace earlier assumptions.\n')
rows_ds = [['TPS3808G01 (U18, U44, U45)', 'Threshold 0.405 V, accuracy $\\pm$2\\,\\% (typ. $\\pm$1\\,\\%); reset delay about 5.5~ms/nF $\\times C_T$ + 0.5~ms, $\\pm$40\\,\\%'],
           ['TPS3702AX33 (U63, U64)', 'SET high: UV 3.23 V, OV 3.37 V; accuracy $\\pm$0.9\\,\\%; hysteresis 0.55\\,\\%'],
           ['TPS3700 (U65)', 'Threshold 0.4 V, accuracy $\\pm$1\\,\\% over temperature'],
           ['TPS3430 (U43)', 'SET0 = SET1 = 1, CWD to VDD through 10 k$\\Omega$: lower window 1.48--2.22 ms, upper window 9.35--12.65 ms'],
           ['TPS7A2601 (U7)', 'Feedback voltage 1.228 / 1.24 / 1.252 V'],
           ['TPS25963x (U83--U85)', 'Current limit 0.113--0.139 A at 7.87 k$\\Omega$, 0.224--0.269 A at 3.83 k$\\Omega$, 0.949--1.051 A at 909 $\\Omega$ (formula 903/R + 0.0112 confirmed); OVLO 1.17 / 1.20 / 1.22 V rising'],
           ['SN74LVC1G17 (U93, U94, U98)', 'VT+ 1.48--1.92 V and VT$-$ 0.89--1.20 V at 3 V; VT+ 2.19--2.74 V and VT$-$ 1.51--1.97 V at 4.5 V (interpolated at 3.3 V)'],
           ['SN74LVC1G14 (U92, U101, U103)', 'VT+ 1.50--1.87 V and VT$-$ 0.84--1.16 V at 3 V; VT+ 2.16--2.74 V at 4.5 V'],
           ['TLV3502 (U13, U14, U33)', 'Offset $\\pm$1 mV typ., $\\pm$6.5 mV max; hysteresis 6 mV; propagation 4.5 ns typ., 6.4 ns max'],
           ['DAC80504 (U17)', 'TUE $\\pm$0.05\\,\\% typ., $\\pm$0.1\\,\\% max FSR; offset $\\pm$1.5 mV max; internal reference 2.495--2.505 V']]
a(table('ll', ['Device', 'Values used'], rows_ds))
"""
t = t[:s] + summ + t[e:]
open(p, 'w', encoding='utf8').write(t)
print('patched')
