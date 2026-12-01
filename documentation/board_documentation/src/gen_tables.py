"""Generates the LaTeX tables of the documentation from the netlist (net.json) and the BOM CSV files."""
import json, csv, re, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from groups import G

ROOT = 'documentation/board_documentation/'
OUT = ROOT + 'tables/'
os.makedirs(OUT, exist_ok=True)
nl = json.load(open(ROOT + 'src/net.json', encoding='utf8'))
C, N = nl['comps'], nl['nets']
ACH = 'fabrication/purchasing/'
DATE = '2026-11-24'


def esc(s):
    s = str(s)
    for a, b in (('\\', r'\textbackslash{}'), ('&', r'\&'), ('%', r'\%'), ('#', r'\#'), ('_', r'\_'), ('$', r'\$'), ('{', r'\{'), ('}', r'\}'), ('~', r'\textasciitilde{}'), ('^', r'\textasciicircum{}')):
        s = s.replace(a, b)
    return s.replace('--', '-{}-')   # no dash ligature in net names


def mpn(s):
    """Part number that may break inside a narrow column."""
    s = s.strip()
    if s.count('(') > s.count(')'):
        s += ')'
    out = esc(s)
    out = re.sub(r'([-/,)])(?=[A-Za-z0-9(])', r'\1\\allowbreak{}', out)
    out = re.sub(r'([A-Za-z0-9]{8})(?=[A-Za-z0-9]{3})', r'\1\\allowbreak{}', out)
    return r'{\ttfamily\hyphenchar\font=-1 ' + out + '}'


def maker(s):
    return {'YAGEO': 'Yageo'}.get(s, s)


def value(v):
    return 'coaxial connector' if v.startswith('Conn_Coaxial') else v


def tt(s):
    return r'\texttt{' + esc(s) + '}'


def nat(r):
    m = re.match(r'([A-Za-z]+)(\d+)', r)
    return (m.group(1), int(m.group(2)))


def unit(v):
    v = v.replace('Ω', ' ohm').replace('µ', 'u')
    return v


# --- BOM data (global list: ref ; value ; footprint ; mpn ; manufacturer ; type ; dnp)
B = {}
with open(ACH + 'BOM_board_all_%s.csv' % DATE, encoding='utf-8-sig') as f:
    for row in csv.DictReader(f, delimiter=';'):
        B[row['Refs']] = row
DESC = {}
for fn in ('BOM_SMD_%s.csv' % DATE, 'BOM_THT_%s.csv' % DATE):
    with open(ACH + fn, encoding='utf-8-sig') as f:
        for row in csv.DictReader(f):
            for r in row['Reference designators'].split(', '):
                DESC[r.strip()] = row['Description']


def short_net(n):
    n = re.sub(r'^Net-\((.*)\)$', r'\1', n)
    n = re.sub(r'^unconnected-.*', 'NC', n)
    return n


def pkg(ref):
    fp = C[ref]['fp'].split(':')[-1]
    return fp


def nets_of(ref):
    pins = C[ref]['pins']
    items = sorted(pins.items(), key=lambda kv: (len(kv[0]), kv[0]))
    return [(p, short_net(n)) for p, (n, f) in items]


def role_cell(ref):
    nn = nets_of(ref)
    if ref in ("J14", "J15"):
        return r"Pin map: Table~\ref{tab:nucleopins}"
    if ref[0] in 'RCDLF' and len(nn) == 2:
        return tt(nn[0][1]) + r' $\rightarrow$ ' + tt(nn[1][1])
    return r'\emph{see Appendix~\ref{app:ic}}' if ref[0] in 'UQ' else ' '.join('%s:%s' % (p, tt(n)) for p, n in nn)


# --- per-group tables
def group_table(g):
    rows = []
    for r in sorted(g['refs'], key=nat):
        if r not in B:
            if r in C and not r.startswith(('H', 'TP')):
                rows.append('%s & %s (\\textbf{DNP}) & %s & %s \\\\' % (r, esc(unit(C[r]['value'])), '\\emph{optional, not in BOM}', role_cell(r)))
            continue
        b = B[r]
        v = unit(value(b['Value']))
        v = mpn(v) if len(v) > 12 and ' ' not in v else esc(v)
        dnp = r' (\textbf{DNP})' if b['DNP'] else ''
        rows.append('%s & %s%s & %s & %s \\\\' % (r, v, dnp, mpn(b['MPN']), role_cell(r)))
    t = [r'{\small', r'\begin{longtable}{@{}l L{3.2cm} L{3.6cm} L{5.3cm}@{}}', r'\toprule', r'\textbf{Ref} & \textbf{Value} & \textbf{Part number} & \textbf{Connection} \\ \midrule', r'\endhead']
    t += rows
    t += [r'\bottomrule', r'\end{longtable}', '}']
    return '\n'.join(t)


for g in G:
    open(OUT + 'parts_%s.tex' % g['id'], 'w', encoding='utf8').write(group_table(g))

# --- Appendix: complete BOM
lines = [r'{\footnotesize', r'\begin{longtable}{@{}l L{2.4cm} L{3.6cm} L{2.9cm} L{4.4cm}@{}}', r'\toprule',
         r'\textbf{Ref} & \textbf{Value} & \textbf{Part number} & \textbf{Manufacturer} & \textbf{Footprint} \\ \midrule', r'\endhead']
for r in sorted(B, key=nat):
    b = B[r]
    lines.append('%s & %s%s & %s & %s & %s \\\\' % (r, esc(unit(value(b['Value']))), r' (DNP)' if b['DNP'] else '', mpn(b['MPN']), esc(maker(b['Manufacturer'])), esc(b['Footprint'].split(':')[-1] if ':' in b['Footprint'] else b['Footprint'])))
lines += [r'\bottomrule', r'\end{longtable}', '}']
open(OUT + 'bom_full.tex', 'w', encoding='utf8').write('\n'.join(lines))

# --- Appendix: IC pin to net tables
lines = [r'{\footnotesize', r'\begin{longtable}{@{}l L{2.6cm} L{10.6cm}@{}}', r'\toprule', r'\textbf{Ref} & \textbf{Part} & \textbf{Pin : net} \\ \midrule', r'\endhead']
for r in sorted(C, key=nat):
    if r[0] not in 'UQ' or r == 'U4' and False:
        continue
    b = B.get(r)
    if not b:
        continue
    pins = ', '.join('%s:%s' % (p, tt(n)) for p, n in nets_of(r))
    lines.append('%s & %s & %s \\\\' % (r, mpn(b['MPN']), pins))
lines += [r'\bottomrule', r'\end{longtable}', '}']
open(OUT + 'ic_pins.tex', 'w', encoding='utf8').write('\n'.join(lines))

# --- Appendix: connector pinouts
FUNC = {
    'J1': 'RF sample, incident (from the directional coupler)', 'J2': 'RF sample, reflected', 'J4': '12 V power input (screw terminal)',
    'J5': 'Interface to the STM32 (signals, 2 x 16)', 'J6': 'GATE input from the generator (BNC)', 'J7': 'GATE output to the amplifier (BNC)',
    'J9': 'Observation header (WD, Out, RESERVED_RESET, CONFIG_VALID, WD_OK_MON, Blanking_MON)', 'J10': 'Analog test header: RMS J1', 'J11': 'Analog test header: RMS J2',
    'J13': 'Tomco DB25 pins 18, 19, 21 (AUX 5 V, SHUTDOWN, GND)', 'J14': 'Nucleo socket CN7', 'J15': 'Nucleo socket CN10',
    'J16': 'Range readback and OV2_TRIP_MON', 'J18': 'External emergency stop, channel 1 (screw terminal)', 'J19': 'External emergency stop, channel 2 (screw terminal)',
    'J20': 'Safety status header', 'J21': 'RF input from the amplifier (BNC)', 'J22': 'RF output to the transducer (BNC)', 'J23': 'Dummy load (BNC)',
    'J24': 'MRI TR input (BNC)', 'J25': 'Dry contact to the mains contactor coil (SMA used as a two-wire contact)', 'J27': 'M8 socket, external emergency stop 1',
    'J28': 'M8 socket, external emergency stop 2', 'J29': '12 V DC jack (centre positive)', 'J30': 'STOP pushbutton (JST XH)', 'J31': 'ARM pushbutton (JST XH)', 'J32': 'Power pushbutton (JST XH)'}
lines = []
for r in sorted((x for x in C if x[0] == 'J'), key=nat):
    nn = nets_of(r)
    lines.append(r'\needspace{9\baselineskip}')
    lines.append(r'\subsection*{%s \quad %s}' % (r, esc(FUNC.get(r, C[r]['value']))))
    lines.append(r'\noindent Part: %s, footprint %s.\par\smallskip' % (tt(B[r]['MPN']) if r in B else '', esc(pkg(r))))
    if r in ('J14', 'J15'):
        lines.append(r'\noindent Pin to net and microcontroller pin: Table~\ref{tab:nucleopins}.\par' + '\n')
        continue
    cols = 2 if len(nn) > 12 else 1
    lines.append(r'{\footnotesize')
    if cols == 2:
        half = (len(nn) + 1) // 2
        lines.append(r'\begin{tabular}{rlrl}\toprule \textbf{Pin} & \textbf{Net} & \textbf{Pin} & \textbf{Net} \\ \midrule')
        for i in range(half):
            a = nn[i]
            b2 = nn[i + half] if i + half < len(nn) else ('', '')
            lines.append('%s & %s & %s & %s \\\\' % (a[0], tt(a[1]), b2[0], tt(b2[1]) if b2[1] else ''))
        lines.append(r'\bottomrule\end{tabular}')
    else:
        lines.append(r'\begin{tabular}{@{}rl@{}}\toprule \textbf{Pin} & \textbf{Net} \\ \midrule')
        for p, n in nn:
            lines.append('%s & %s \\\\' % (p, tt(n)))
        lines.append(r'\bottomrule\end{tabular}')
    lines.append('}\n')
open(OUT + 'connectors.tex', 'w', encoding='utf8').write('\n'.join(lines))

# --- Appendix: net list
lines = [r'{\footnotesize', r'\begin{longtable}{@{}L{4.2cm} L{11cm}@{}}', r'\toprule \textbf{Net} & \textbf{Connected pins} \\ \midrule', r'\endhead']
for name in sorted(N, key=lambda s: (s.startswith('Net-') or s.startswith('unconnected'), s)):
    if name.startswith('unconnected'):
        continue
    pins = sorted(N[name], key=lambda x: (nat(x[0]), x[1]))
    txt = ', '.join('%s.%s' % (r, p) for r, p, f in pins)
    lines.append('%s & %s \\\\' % (tt(short_net(name)), esc(txt)))
lines += [r'\bottomrule', r'\end{longtable}', '}']
open(OUT + 'nets.tex', 'w', encoding='utf8').write('\n'.join(lines))

# --- Test points
MEANING = {1: 'J1 upper threshold', 2: 'J1 lower threshold', 3: 'RF-activity window, upper', 4: 'RF-activity window, lower', 5: 'DAC internal 2.5 V reference',
           6: '1.25 V RF bias', 7: 'Arming latch', 8: 'RF recently present', 9: 'All conditions good', 10: 'Ground', 11: 'Divided RMS, J1', 12: 'Divided RMS, J2',
           13: 'AC-coupled and biased RF, J1', 14: '1.25 V RF bias', 15: 'Comparator trip', 16: 'ADC 3.0 V reference', 17: 'ADC input: RMS J1', 18: 'ADC input: RMS J2',
           19: 'ADC input: J1 upper threshold', 20: 'ADC input: J1 lower threshold', 21: 'ADC input: J2 upper threshold', 22: 'ADC input: J2 lower threshold',
           23: 'ADC input: half of +5 V', 24: 'ADC input: half of +3.3 V', 25: 'Copy of the generator GATE', 26: 'Copy of the amplifier GATE', 27: 'J2 upper threshold',
           28: 'J2 lower threshold', 29: 'J2 comparator input', 30: 'J2 comparator trip', 31: 'Series switch command', 32: 'Shunt command', 33: 'Cut-off state check',
           34: 'MRI TR after the Schmitt inverter', 35: 'Contactor command'}
lines = [r'{\small', r'\begin{longtable}{@{}l L{4cm} L{9cm}@{}}', r'\toprule \textbf{Ref} & \textbf{Net} & \textbf{Meaning} \\ \midrule', r'\endhead']
for r in sorted((x for x in C if x.startswith('TP')), key=nat):
    nn = nets_of(r)
    lines.append('%s & %s & %s \\\\' % (r, tt(nn[0][1]) if nn else '', esc(MEANING[nat(r)[1]])))
lines += [r'\bottomrule', r'\end{longtable}', '}']
open(OUT + 'testpoints.tex', 'w', encoding='utf8').write('\n'.join(lines))

# --- counts
import collections
cnt = collections.Counter()
for r in B:
    cnt[(B[r]['Type'], bool(B[r]['DNP']))] += 1
print(cnt, len(B))
print('tables ok', len(G))
