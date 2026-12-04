# -*- coding: utf-8 -*-
"""Writes chapters/16_simulations.tex and generated/numbers.tex from hardware/simulation/results/tolerances_20261124/results.json. Run from the project root."""
import json
R = json.load(open('hardware/simulation/results/tolerances_20261124/results.json'))
BS = chr(92)
E = BS + BS
H = BS + 'hline'


def esc(s):
    return s.replace('&', BS + '&').replace('%', BS + '%').replace('_', BS + '_')


def table(spec, head, rows, widths=None):
    n = len(spec)
    first = 4.6 if n > 3 else 6.0
    w = (15.0 - 0.30 * n - first) / (n - 1)
    ra = '>{' + BS + 'raggedright' + BS + 'arraybackslash}'
    cols = '|' + ra + 'p{%.2fcm}' % first + ''.join('|' + ra + 'p{%.2fcm}' % w for _ in range(n - 1)) + '|'
    t = BS + 'begin{tabular}{' + cols + '}\n' + H + ' ' + ' & '.join(BS + 'textbf{' + h + '}' for h in head) + ' ' + E + ' ' + H + '\n'
    for r in rows:
        t += ' & '.join(r) + ' ' + E + ' ' + H + '\n'
    return t + BS + 'end{tabular}\n\n'


FIT = 'C182 = 1.2 nF, C184 = 3.3 nF, C198 = 3.3 nF (fitted)'
OLD = 'C182 = 1.5 nF, C184 = 2.2 nF, C198 = 2.2 nF'
cf = R['cutoff'][FIT]
cc = R['cutoff_corners'][FIT]
us = lambda a, b: '%.2f--%.2f' % (a / 1000, b / 1000)

# ---- macros used by the other chapters
N = []
N.append(BS + 'newcommand{' + BS + 'SOrange}{' + us(cf['series_open']['p001'], cf['series_open']['p999']) + '}')
N.append(BS + 'newcommand{' + BS + 'SCrange}{' + us(cf['shunt_close']['p001'], cf['shunt_close']['p999']) + '}')
N.append(BS + 'newcommand{' + BS + 'SCLrange}{' + us(cf['series_close']['p001'], cf['series_close']['p999']) + '}')
N.append(BS + 'newcommand{' + BS + 'DOrange}{' + us(cf['dummy_open']['p001'], cf['dummy_open']['p999']) + '}')
N.append(BS + 'newcommand{' + BS + 'GAPmc}{%.0f}' % cf['gap_min_ns'])
N.append(BS + 'newcommand{' + BS + 'GAPcorner}{%.0f}' % cc['gap_cut'])
N.append(BS + 'newcommand{' + BS + 'SOcorner}{%.2f}' % (cc['series_open_max'] / 1000))
N.append(BS + 'newcommand{' + BS + 'SCcornerMin}{%.2f}' % (cc['shunt_close_min'] / 1000))
N.append(BS + 'newcommand{' + BS + 'SCcornerMax}{%.2f}' % (cc['shunt_close_max'] / 1000))
N.append(BS + 'newcommand{' + BS + 'POverlapOld}{%.0f}' % (100 * R['cutoff'][OLD]['P_overlap_cut']))
open('documentation/board_documentation/generated/numbers.tex', 'w', encoding='utf8').write('\n'.join(N) + '\n')

L = []
a = L.append
a(BS + 'chapter{Simulation and tolerance analysis}' + BS + 'label{ch:sim}')
a('''This chapter gives the tolerance analysis of the circuit as described in this document. The LTspice transient runs (cut-off sequence, worst-case campaign, noise robustness, RMS chain, TR input) are \\emph{nominal}. The worst-case LTspice campaign uses ideal gate drivers at 15~V and timing capacitors C182, C184, C198 of 1.5, 2.2 and 2.2~nF, not the fitted values. The study below is a Monte-Carlo analysis of 200\\,000 random boards per case, with the tolerances of the actual part numbers of the bill of materials, completed by a deterministic corner calculation in which all extremes are taken together.

\\section{Method and assumptions}
Each resistor, capacitor, reference, threshold and delay is drawn uniformly inside its tolerance band (a conservative choice compared with a Gaussian). The circuit equations are those of the blocks of chapters~\\ref{ch:ch04_power} to~\\ref{ch:ch10_mcu}. The timing model reproduces the nominal LTspice cut-off run within 2\\,\\% when it uses the same symmetric 1.65~V gate threshold and 75~ns driver delay (series open 1115~ns against 1136~ns; shunt close 1600~ns against 1606~ns).

\\begin{warning}
The tolerance study is analytical (Python), not a transient LTspice run, and it rests on the assumptions below. Its results are only as good as these assumptions; they do not replace the bench measurements of chapter~\\ref{ch:bringup}.
\\end{warning}

\\begin{itemize}''')
for s in R['assumptions']:
    a('\\item ' + esc(s.replace(' (read in the PDF)', '').replace('TSR 0.5-2465 output +-3 %', 'U80 output taken as +-3 % (TSR 1-2465: +-2 %)').replace('Yageo RC0603FR /', 'Yageo RC0603FR, AC0603FR /')).replace('+-', '$\\pm$').replace(' uF', '~$\\mu$F').replace('1 uF', '1~$\\mu$F').replace('25 C', '25~\\textdegree C'))
a(BS + 'end{itemize}')

# ---- cut-off
a(BS + 'section{Cut-off sequence with tolerances}')
a('Delays are measured from the Blanking edge. The three rules are: (1) the series switch opens before the shunt closes; (2) on resume the shunt opens before the series switch closes; (3) the dummy load opens last on resume.\n')
rows = []
for k, v in R['cutoff'].items():
    if k != FIT:
        continue
    kc = R['cutoff_corners'][k]
    rows.append([esc(k.replace(' (fitted)', '')), '%.0f (%.0f--%.0f)' % (v['series_open']['mean'], v['series_open']['p001'], v['series_open']['p999']),
                 '%.0f (%.0f--%.0f)' % (v['shunt_close']['mean'], v['shunt_close']['p001'], v['shunt_close']['p999']),
                 '%.1f\\,\\%%' % (100 * v['P_overlap_cut']), '%.0f' % v['gap_min_ns'], '%.0f' % kc['gap_cut'], '%.1f\\,\\%%' % (100 * v['P_dummy_not_last'])])
a(table('lrrrrrr', ['Capacitor set', 'Series opens (ns)', 'Shunt closes (ns)', 'Overlap', 'Margin, random (ns)', 'Margin, corner (ns)', 'Rule 3 broken'], rows))
a('''\\begin{figure}[H]\\centering
\\includegraphics[trim=259.2bp 0bp 0bp 0bp,clip,width=.62\\linewidth]{figures/sim_cutoff_mc.pdf}
\\caption{Distribution of the series-open and shunt-close delays over 200\\,000 random boards.}
\\end{figure}

\\begin{keyfact}
\\textbf{Result.} The 74LVC1G17 Schmitt trigger is asymmetric (datasheet: VT$-$ about 1.0--1.4~V and VT$+$ about 1.6--2.1~V at 3.3~V). With C182 = 1.2~nF, C184 = 3.3~nF and C198 = 3.3~nF the series switch opens after \\SOrange{}~$\\mu$s and shunt closed \\SCrange{}~$\\mu$s (0.1 to 99.9\\,\\% of the boards); the smallest margin between the two is \\GAPmc{}~ns over 200\\,000 random boards and \\GAPcorner{}~ns at the corner where every parameter is at its unfavourable extreme (resistors $\\pm$1\\,\\%, capacitors $\\pm$5\\,\\%, logic supply 3.135--3.465~V, thresholds and driver delays at their limits). Resume order and dummy-load order hold at every corner.
\\end{keyfact}

Tomco GATE (datasheet DS006697C): falling-edge delay 500~ns typical, fall time 150~ns, rising-edge delay 1~ms typical. The RF starts to fall about 0.5~$\\mu$s after the GATE input falls (datasheet typical values, no maximum given); this delay is not included in the cut-off sequence below, and on resume the RF appears about 1~ms after Blanking rises, long after the series switch has closed (\\SCLrange{}~$\\mu$s). The datasheet gives no maximum for the falling-edge delay, so the delay from a fault to the extinction of the RF at the transducer port is a system-level quantity (chapter~\\ref{ch:verif}).

The shunt closes after \\SCrange{}~$\\mu$s, so the transducer node stays floating, clamped by the TVS D4, for up to about 2.6~$\\mu$s (chapter~\\ref{ch:verif}, limitation on transducer stress).''' )

# ---- fast thresholds
a(BS + 'section{Fast detection thresholds}')
a('For each operating point the DAC code is computed for the nominal amplitude, then the trip amplitude is evaluated on random boards: Thevenin network resistors (0.1\\,\\%), reference (0.2\\,\\%), DAC error (2.5~mV), comparator offset (6.5~mV) with 6~mV hysteresis (total budget $\\pm$9.5~mV), buffer gain (0.1\\,\\% resistors). The error is expressed on the amplitude and on the power ($P\\propto V^2$). The lower threshold, directivity, carrier phase and dynamic errors are not included.\n')
rows = []
for k, v in R['fast'].items():
    rows.append([esc(k), '%.3f' % v['vpk_V'], '%.2f--%.2f' % (v['dv_mV']['p001'], v['dv_mV']['p999']), '%.1f to +%.1f' % (v['dP_percent']['p001'], v['dP_percent']['p999'])])
a(table('lrrr', ['Operating point', 'Amplitude (V)', 'Trip error (mV)', 'Power error (\\%)'], rows))
w = R['detect_window_mV']
a('The RF-activity half-window set by RV1 (nominal 29 to 86~mV) ranges from %.0f to %.0f~mV over the 0.1--99.9\\,\\%% of boards (extremes %.0f and %.0f~mV). Against the comparator offset and five times the simulated noise (268~$\\mu$V RMS) the window never collapses (probability %.0f).\n' % (w['p001'], w['p999'], w['min'], w['max'], R['detect_false_P']))
a('\\begin{keyfact}The trip point error is dominated by the fixed offsets (about $\\pm$13~mV at the extremes): about $\\pm$3\\,\\% in power at 100~W, 15~W and 10~W (J1), but about $\\pm$10\\,\\% at 1~W (J1) and 0.1~W (J2) because the amplitude is smaller. Margins in the firmware profile must include these values.\\end{keyfact}')

# ---- supervisors
a(BS + 'section{Supervisors, eFuses and rails}')
a('Rail voltage distribution against each protection threshold. The \\emph{worst margin} is the smallest distance between a threshold and the rail over all boards; a negative value would mean a false trip.\n')
rows = []
for rail, d in R['supervisors'].items():
    for tn, tv in d.items():
        if tn == 'rail':
            continue
        rows.append([rail, esc(tn), '%.3f--%.3f' % (tv['min'], tv['max']), '%.3f--%.3f' % (d['rail']['min'], d['rail']['max']), '%.0f mV' % (tv['margin_min_V'] * 1000), '%.2f\\,\\%%' % (100 * tv['P_false_trip'])])
a(table('llrrrr', ['Rail', 'Threshold', 'Range (V)', 'Rail range (V)', 'Worst margin', 'False trip'], rows))
m5 = R['supervisors']['+5 V']['eFuse OVLO']['margin_min_V'] * 1000
m5b = R['supervisors']['+5 V']['OV (U64)']['margin_min_V'] * 1000
a('With the datasheet accuracies (U7 feedback 1.228--1.252 V, TPS3702 $\\pm$0.9\\,\\%%, TPS25963x OVLO 1.17--1.22 V) the 5~V overvoltage protections keep a worst-case margin of %.0f~mV (eFuse U84 lockout) and %.0f~mV (window supervisor U64) above the regulator output on all boards.\n' % (m5, m5b))

# ---- rail monitor
a(BS + 'section{MCU rail monitor}')
rows = []
for k, v in R['rail_monitor'].items():
    rows.append([k, '%.1f to +%.1f\\,\\%%' % (v['err_percent']['p001'], v['err_percent']['p999']), '%.2f V' % v['margin_lo'], '%.2f V' % v['margin_hi'], '%.2f\\,\\%%' % (100 * v['P_false'])])
a(table('lrrrr', ['Rail', 'Reading error', 'Min margin to lower limit', 'Min margin to upper limit', 'False alarm'], rows))
a('The dividers (1\\,\\% resistors, 12-bit ADC, VREFINT correction) give about $\\pm$2\\,\\% error. The margins include the spread of each rail. The firmware windows (12~V 9.0--14.5~V, 6.5~V 6.0--7.0~V, 5~V 4.75--5.25~V, 3.3~V 3.0--3.55~V) leave positive margin on every board at 25 \\textdegree C. The MIC5239-3.3 output stays within 3.23--3.37~V over its full temperature range; the 3.3~V window (below the eFuse lockout of 3.54--3.75~V) covers that range with the reading error.\n')

# ---- time constants & currents
a(BS + 'section{Time constants and currents}')
rows = [[esc(k).replace('(us)', '($\\mu$s)').replace('2 us', '2~$\\mu$s').replace('R15||R109||R110', 'R15 $\\parallel$ R109 $\\parallel$ R110').replace('R15\\textbar{}\\textbar{}R109\\textbar{}\\textbar{}R110', 'R15 $\\parallel$ R109 $\\parallel$ R110'), '%.3g' % v['min'], '%.3g' % v['max']] for k, v in R['time_constants'].items()]
a(table('lrr', ['Quantity', 'Minimum', 'Maximum'], rows))
rows = [[esc(k).replace(' ohm', '~$\\Omega$'), '%.2f' % v['min'], '%.2f' % v['max']] for k, v in R['currents'].items()]
a(table('lrr', ['Current', 'Minimum', 'Maximum'], rows))
a('The AQZ192 input current meets the 10 to 30~mA recommended operating range of the datasheet over the whole rail range. Current limit of the eFuses with $\\pm$1\\,\\% resistor and $\\pm$9\\,\\% device tolerance (formula 903/R + 0.0112, confirmed by the TPS2596 datasheet table):\n')
rows = [[k, '%.2f' % v['min'], '%.2f' % v['max']] for k, v in R['efuse_limits_A'].items()]
a(table('lrr', ['eFuse', 'Minimum (A)', 'Maximum (A)'], rows))
a('The TRX\\_CUT\\_OK filter keeps a ratio of at least 45 against the longest cut-off step (3.7~$\\mu$s), so no false fault is raised during a normal cut-off. With the minimum TTL high level (2.4~V) the TR input LED still carries 2--3~mA, enough to drive the optocoupler. The 6.5~V eFuse limit (0.41 to 0.50~A) stays below the 1~A rating of the module U80.\n')

# ---- watchdog
w = R['watchdog']
a(BS + 'section{Watchdog}')
a('The firmware kicks every %.0f~ms (clock error 1\\,\\%%). The TPS3430 window is %.2f to %.2f~ms: margin to the early limit %.2f~ms, to the late limit %.2f~ms. A missed kick is detected within 12.65~ms.\n' % (w['period_ms'], w['window_ms'][0], w['window_ms'][1], w['margin_early_ms'], w['margin_late_ms']))

# ---- faults
a(BS + 'section{Fault injection on the decision chain}')
a('Each case forces one condition of the authorisation chain and evaluates the logic of chapter~\\ref{ch:ch05_logic}. The chain is also checked exhaustively: all %d combinations of the 8 conditions, idle check, ARM edge, previous latch state and \\net{Out} are evaluated; \\net{Blanking} is high in %d cases where a condition is missing. This check covers the ideal logic table only: it does not cover a stuck gate, a missing load or a failed switch.\n' % (R['exhaustive_cases'], R['exhaustive_violations']))
rows = [[esc(f['case']), str(f['CLEAR_N']), str(f['ARMED']), str(f['Blanking'])] for f in R['faults']]
a(table('lccc', ['Case', 'CLEAR\\_N', 'ARMED', 'Blanking'], rows))

# ---- summary
a(BS + 'section{Summary}')
a('''\\begin{tabular}{|c|L{5.2cm}|L{5cm}|L{3.2cm}|}
\\hline \\textbf{No.} & \\textbf{Result} & \\textbf{Consequence} & \\textbf{Verification}\\\\ \\hline
1 & Series-open to shunt-close margin: \\GAPmc{}~ns (random draws), \\GAPcorner{}~ns (extreme corner) & Order of the cut-off holds under the stated assumptions & Bench: $V_{GS}$ order and RF extinction\\\\ \\hline
2 & 5~V window margins: 53~mV (overvoltage U64), 61~mV (eFuse U84 lockout) & No nuisance trip expected & Measure U7\\\\ \\hline
3 & Fast trip error about $\\pm$3\\,\\% (high power) to $\\pm$10\\,\\% (low power) & Profile margins must cover it & Calibration\\\\ \\hline
4 & 6.5~V eFuse limit 0.41--0.50~A, module rated 1~A & The simulated load in emission stays below this limit (chapter 4) & Measure the load; R217 raises the limit if needed\\\\ \\hline
5 & Decision chain: no single missing condition lets Blanking go high (4096 cases) & Model of the logic consistent with the stated equations & Fault injection on the bench\\\\ \\hline
6 & Rail monitor, watchdog, filters, LED and relay currents: positive margins & No issue found & None\\\\ \\hline
\\end{tabular}
''')

a(BS + 'section{Datasheet values used}')
a('The following values come from the manufacturer datasheets.\n')
rows_ds = [['TPS3808G01 (U18, U44, U45)', 'Threshold 0.405 V, accuracy $\\pm$2\\,\\% (typ. $\\pm$1\\,\\%); reset delay about 5.7~ms/nF $\\times C_T$ + 0.5~ms, $\\pm$40\\,\\%'],
           ['TPS3702AX33 (U63, U64)', 'SET high: UV 3.23 V, OV 3.37 V; accuracy $\\pm$0.9\\,\\%; hysteresis 0.55\\,\\%'],
           ['TPS3700 (U65)', 'Threshold 0.4 V, accuracy $\\pm$1\\,\\% over temperature'],
           ['TPS3430 (U43)', 'SET0 = SET1 = 1, CWD to VDD through 10 k$\\Omega$: lower window 1.48--2.22 ms, upper window 9.35--12.65 ms'],
           ['TPS7A2601 (U7)', 'Feedback voltage 1.228 / 1.24 / 1.252 V'],
           ['TPS25963x (U83--U85)', 'Current limit 0.113--0.139 A at 7.87 k$\\Omega$, 0.224--0.269 A at 3.83 k$\\Omega$, 0.949--1.051 A at 909 $\\Omega$ (formula 903/R + 0.0112 confirmed); OVLO 1.17 / 1.20 / 1.22 V rising'],
           ['SN74LVC1G17 (U93, U94, U98)', 'VT+ 1.48--1.92 V and VT$-$ 0.89--1.20 V at 3 V; VT+ 2.19--2.74 V and VT$-$ 1.51--1.97 V at 4.5 V (interpolated at 3.3 V)'],
           ['SN74LVC1G14 (U92, U101, U103)', 'VT+ 1.50--1.87 V and VT$-$ 0.84--1.16 V at 3 V; VT+ 2.16--2.74 V at 4.5 V'],
           ['TLV3502 (U13, U14, U33)', 'Offset $\\pm$1 mV typ., $\\pm$6.5 mV max; hysteresis 6 mV; propagation 4.5 ns typ., 6.4 ns max'],
           ['DAC80504 (U17)', 'TUE $\\pm$0.05\\,\\% typ., $\\pm$0.1\\,\\% max FSR; offset $\\pm$1.5 mV max; internal reference 2.495--2.505 V'],
           ['TRACO TSR 1-2465 (U80)', 'Input 9--36 V; output 6.5 V $\\pm$2\\,\\% at full load; continuous short-circuit protection with automatic recovery; no minimum load; maximum output capacitance 470 $\\mu$F; no-load input current 1 mA typ.'],
           ['MIC5239-3.3YS (U1)', 'Output accuracy $\\pm$1\\,\\% at 25 \\textdegree C and $\\pm$2\\,\\% over temperature; input 2.3--30 V; dropout 350 mV typ. at 500 mA; stable with at least 3.3 $\\mu$F at the output; SOT-223 pinout 1 IN, 2 GND, 3 OUT'],
           ['LTC6993-2 (U46)', 'Rising-edge, retriggerable; $t_{OUT}=N_{DIV}\\,R_{SET}/50\\,\\mathrm{k\\Omega}\\times1\\,\\mu$s; $N_{DIV}=1$ with DIV on GND: 9.98 $\\mu$s $\\pm$6\\,\\%; TSOT-23 pinout matches the schematic'],
           ['ADL5511 (U8, U9)', 'Supply 4.75--5.25 V; ENBL $\\geq$ 3.6 V; range $-29$ to +17 dBm; FLT1/2/3/4 equations confirm the capacitors chosen for a 517 kHz carrier (corners 16, 85, 78 and 18 kHz)'],
           ['STGAP2S (U86, U89, U99)', 'Variant with single output and Miller clamp; VDD 3.1--5.5 V; VH 9.6--26 V, UVLO on 9.1 V typ.; propagation 50/75/90 ns at VDD = 5 V; standby only if IN+ and IN$-$ are both high (IN$-$ is grounded here)'],
           ['Murata MEJ1S0512SC (U87, U90, U100)', '5 V to 12 V, 83 mA (1 W), unregulated: load regulation 4.5\\,\\% typ., 7\\,\\% max from 10 to 100\\,\\% load; no minimum load; 5.2 kVDC isolation; short-circuit protection 48 h'],
           ['Panasonic AQZ192 (U4)', 'LED current 10--30 mA recommended, VF 1.17 V (10 mA), 1.5 V max; turn-on 1.0 ms typ., 3 ms max; turn-off 0.11 ms typ., 1 ms max; maximum 0.5 operations per second; load 60 V, 10 A'],
           ['Tomco BT-AlphaS-CW', 'GATE: logic low = blank; delay rising 1 ms typ., falling 500 ns typ.; GATE rise 300 ns, fall 150 ns; output limited to about 120 W; tolerates VSWR 2:1 at full power']]
tb = table('ll', ['Device', 'Values used'], rows_ds)
a(tb.replace(BS + 'begin{tabular}', BS + 'begin{longtable}').replace(BS + 'end{tabular}', BS + 'end{longtable}'))
open('documentation/board_documentation/chapters/16_simulations.tex', 'w', encoding='utf8').write('\n'.join(L))
print('ok')
