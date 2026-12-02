# -*- coding: utf-8 -*-
"""Generates the functional chapters (one section per group) in documentation/board_documentation/generated/."""
import os, sys, glob
sys.path.insert(0, os.path.dirname(__file__))
from groups import G
import content_b
from content_a import C
from content_how import H
import content_fix
from content_notes import X
import re

ROOT = 'documentation/board_documentation/'
GEN = ROOT + 'generated/'
os.makedirs(GEN, exist_ok=True)
GM = {g['id']: g for g in G}
import json
CROPS = json.load(open(ROOT + 'src/crops.json'))
SHEET = {'board_safety': 'root sheet', 'interlock': 'Safety logic / shutdown', 'fast_detection': 'Fast RF detection', 'rms_measurement': 'Analog / J1 A+B / J2',
         'monitoring_adc': 'ADC monitoring / logging', 'interface_tomco': 'Tomco interface', 'transducer_cutoff': 'Transducer cut-off', 'support_nucleo': 'Nucleo F401RE support'}
CHAPTERS = [
    ('ch04_power', 'Power supply', 'chapters/04_power.tex', ['P1', 'P2', 'P3', 'P4', 'P5', 'P6']),
    ('ch05_logic', 'Safety logic', 'chapters/05_logic.tex', ['L1', 'L2', 'L3', 'L4', 'L5', 'L6', 'L7', 'L8', 'L9', 'L10', 'L11', 'L12']),
    ('ch06_detect', 'Fast RF detection', 'chapters/06_detect.tex', ['D1', 'D2', 'D3', 'D4', 'D5', 'D6', 'D7']),
    ('ch07_meas', 'RMS measurement and ADC monitoring', 'chapters/07_meas.tex', ['M1', 'M2', 'M3', 'A1', 'A2', 'A3', 'A4', 'A5']),
    ('ch08_amp', 'Amplifier interface', 'chapters/08_amp.tex', ['T1', 'T2', 'S1']),
    ('ch09_cutoff', 'Transducer cut-off', 'chapters/09_cutoff.tex', ['C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'C7']),
    ('ch10_mcu', 'MCU interface and monitoring', 'chapters/10_mcu.tex', ['P7', 'N2', 'S2', 'S3', 'N1']),
    ('ch11_operator', 'Operator interface', 'chapters/11_operator.tex', ['S4', 'S5']),
]


def bullets(items):
    return '\\begin{itemize}[nosep,leftmargin=1.2em]\n' + '\n'.join('\\item ' + i for i in items) + '\n\\end{itemize}\n'


def fig(files, cap, h='.40'):
    out = '\\begin{figure}[H]\\centering\n'
    for f in files:
        out += '\\includegraphics[width=\\linewidth,height=%s\\textheight,keepaspectratio]{images/%s}\\\\[2pt]\n' % (h, f)
    out += '\\caption{%s}\n\\end{figure}\n' % cap
    return out


SKIP = ('No adjustment', 'No intrinsic timing', 'Same as')


def runin(label, items):
    items = [x for x in items if not x.startswith(SKIP)]
    if not items:
        return ''
    return '\\par\\smallskip\\noindent\\textbf{%s.} %s\n' % (label, ' '.join(items))


def section(i):
    g = GM[i]
    d = C[i]
    t = '\\Needspace{14\\baselineskip}\n\\section{%s}\\label{sec:%s}\n' % (g['title'].replace('_', '\\_'), i)
    t += '\\noindent\\textbf{Function.} %s\\unskip\\nobreak\\hfill\\penalty50\\hspace{1em}\\null\\nobreak\\hfill{\\footnotesize Block %s, sheet: %s}\\par\\smallskip\n' % (d['role'], i, SHEET[g['sheet']])
    cr = CROPS.get(i)
    if cr:
        K = 72 / 25.4
        bx = cr['boxes']
        # two extracts share a row only when both are narrow; a wide one gets the full line
        rows = []
        for b in bx:
            if rows and len(rows[-1]) == 1 and (b[2] - b[0]) + (rows[-1][0][2] - rows[-1][0][0]) <= 130:
                rows[-1].append(b)
            else:
                rows.append([b])
        hrow = '.32' if len(rows) == 1 else ('.25' if len(rows) == 2 else '.19')
        t += '\\begin{figure}[H]\\centering\n'
        for r, row in enumerate(rows):
            tot = sum((b[2] - b[0]) / (b[3] - b[1]) for b in row)
            for (x0, y0, x1, y1) in row:
                x0, y0, x1, y1 = x0 - 2, y0 - 2, x1 + 2, y1 + 2
                fr = 0.96 * ((x1 - x0) / (y1 - y0)) / tot
                if len(row) == 1:   # do not blow up a small extract to the full line
                    fr = min(0.96, max(0.45, (x1 - x0) / 120))
                t += ('\\includegraphics[page=%d,trim=%.1f %.1f %.1f %.1f,clip,width=%.3f\\linewidth,height=%s\\textheight,keepaspectratio]{figures/schematic_all.pdf}\\hfill\n'
                      % (cr['page'], x0 * K, (cr['ph'] - y1) * K, (cr['pw'] - x1) * K, y0 * K, fr, hrow))
            t += '\\\\[3pt]\n' if r < len(rows) - 1 else ''
        t += '\\caption{Block %s: schematic extract.}\n\\end{figure}\n' % i
    t += '\\noindent ' + H[i] + '\n'
    if d['eq']:
        lines = []
        for e in d['eq']:
            if e.startswith(('V_{OV\_HI}\in','V_{DET')):
                continue
            e = re.sub(r'\\quad\\text\{\(matches.*$', '', e)
            e = re.sub(r'\\ \\ \(\\text\{profile.*$', r'\\ \\ \\text{(coefficients $a$, $b$ of the calibration profile)}', e)
            e = re.sub(r'\\quad\(10\.7.*$', '', e)
            e = re.sub(r'\\quad\(\\pm29.*$', '', e)
            lines += [p.strip() for p in e.split('\\qquad')]
        t += '\\begin{gather*}\n' + ' \\\\\n'.join(lines) + '\n\\end{gather*}\n'
    if X.get(i):
        t += '\\par\\noindent ' + X[i] + '\n'
    t += '\\Needspace{7\\baselineskip}\n\\par\\smallskip\\noindent\\textbf{Components.}\\nopagebreak\n\\input{tables/parts_%s.tex}\n\\bigskip\n' % i
    return t


used = set()
for fn, title, intro, ids in CHAPTERS:
    s = '\\chapter{%s}\\label{ch:%s}\n\\input{%s}\n' % (title, fn, intro)
    for i in ids:
        s += section(i)
        used.add(i)
    open(GEN + fn + '.tex', 'w', encoding='utf8').write(s)
missing = [g['id'] for g in G if g['id'] not in used]
print('chapters ok; groups not placed:', missing)
