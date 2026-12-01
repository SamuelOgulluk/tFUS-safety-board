"""Nucleo socket pin map table (J14 = CN7, J15 = CN10) from the netlist and the firmware pin map."""
import json, csv, re, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from gen_tables import esc, tt, short_net, nets_of, C

MCU = {}
with open('firmware/stm32f401/pinmap.csv', encoding='utf-8-sig') as f:
    for row in csv.DictReader(f, delimiter=';'):
        MCU[row['Net']] = (row['MCU_pin'], row['Direction'])
EXTRA = {'PA_PWR_REQ': ('PC10', 'output'), 'CONFIG_OK_MON': ('PC11', 'input'), 'CLEAR_N_MON': ('PD2', 'input'), 'TRX_CUT_OK_MON': ('PC12', 'input'),
         'WD_OK_MON': ('PB7', 'input'), 'PWR5_OK_MON': ('PA11', 'input'), 'HW_SUPPLY_OK_MON': ('PA12', 'input'), 'RAIL_12V_MON': ('PC5', 'analog'),
         'RAIL_6V5_MON': ('PA6', 'analog'), 'RAIL_5V_MON': ('PA7', 'analog'), 'RAIL_3V3_MON': ('PB1', 'analog'), 'V_DET_HI_MON': ('PC4', 'analog'),
         'TR_IN': ('PB6', 'input (TIM4\\_CH1)')}
rows = []
for sock, cn in (('J14', 'CN7'), ('J15', 'CN10')):
    for p, n in sorted(nets_of(sock), key=lambda x: int(x[0])):
        pad = int(p)
        npin = pad + 1 if pad % 2 else pad - 1
        if n == 'NC':
            continue
        if n.startswith('Pin_') or 'Pin_' in n:
            continue
        m = MCU.get(n) or EXTRA.get(n)
        kind = ''
        if n in ('GND', '+5V', '+3.3V'):
            kind = 'power'
        rows.append((sock, pad, cn, npin, n, m[0] if m else ('-' if kind else '?'), (m[1] if m else kind)))
lines = [r'{\footnotesize', r'\begin{longtable}{@{}l r l r l l l@{}}', r'\toprule \textbf{Socket} & \textbf{Pad} & \textbf{Nucleo} & \textbf{Pin} & \textbf{Net} & \textbf{STM32 pin} & \textbf{Direction} \\ \midrule', r'\endhead']
for s, pad, cn, npin, n, mp, d in rows:
    lines.append('%s & %d & %s & %d & %s & %s & %s \\\\' % (s, pad, cn, npin, tt(n), mp, d))
lines += [r'\bottomrule', r'\end{longtable}', '}']
open('documentation/board_documentation/tables/nucleo_pins.tex', 'w', encoding='utf8').write('\n'.join(lines))
unk = [r for r in rows if r[5] == '?']
print(len(rows), 'rows; unknown MCU pin:', [(r[0], r[1], r[4]) for r in unk])
