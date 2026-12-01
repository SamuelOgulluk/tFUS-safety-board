# -*- coding: utf-8 -*-
"""Figures of the full-board LTspice campaign (chapter 16) from results_integrale.json. Run from the project root."""
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

R = json.load(open('hardware/simulation/ltspice/carte_integrale_20261130/results_integrale.json'))
OUT = 'documentation/board_documentation/figures/'
NAMES = [('nominal', 'Out removed (nominal)'), ('overpower', 'Overpower trip'), ('short', 'Transducer short'),
         ('open', 'Transducer open'), ('brownout', '12 V dip'), ('estop', 'Emergency stop'),
         ('ignore_gate', 'GATE ignored')]
FREQS = [200, 400, 800, 1000]
plt.rcParams.update({'font.size': 8, 'axes.spines.top': False, 'axes.spines.right': False})


def get(name, key):
    return [x.get(key) for x in R if x['name'] == name and x.get('status') == 'done']


# Figure 1: time from the event to each action (log scale), range over the four carriers
steps = [('t_blanking_fall_us', 'Blanking falls', '#4c78a8'), ('t_series_open_us', 'Series switch open', '#f58518'),
         ('t_shunt_close_us', 'Shunt closed', '#54a24b'), ('t_shutdown_fall_us', 'Amplifier SHUTDOWN', '#b279a2')]
fig, ax = plt.subplots(figsize=(7.2, 3.6))
h = 0.2
seen = set()
for i, (n, lab) in enumerate(NAMES):
    for j, (k, sl, col) in enumerate(steps):
        v = [x for x in get(n, k) if x is not None]
        if not v:
            continue
        y = i + (j - 1.5) * h
        lo, hi = max(min(v), 0.03), max(v)
        ax.barh(y, hi, height=h * 0.85, color=col, label=sl if sl not in seen else None)
        seen.add(sl)
        if hi > lo * 1.05:
            ax.plot([lo, hi], [y, y], color='k', lw=0.8)
ax.set_xscale('log')
ax.set_xlim(0.03, 3000)
ax.set_yticks(range(len(NAMES)))
ax.set_yticklabels([l for _, l in NAMES])
ax.invert_yaxis()
ax.set_xlabel('Time after the event (µs, log scale)')
ax.axvline(1000, color='grey', ls=':', lw=0.8)
ax.legend(loc='lower center', bbox_to_anchor=(0.5, 1.0), frameon=False, ncol=4, fontsize=7)
ax.grid(axis='x', alpha=0.3)
fig.tight_layout()
fig.savefig(OUT + 'plot_fullboard_times.pdf')
plt.close(fig)

# Figure 2: peak drain-source voltage of the series switch, per scenario and carrier
fig, ax = plt.subplots(figsize=(7.2, 3.0))
w = 0.2
cols = ['#9ecae1', '#6baed6', '#3182bd', '#08519c']
for j, f in enumerate(FREQS):
    vals = []
    for n, _ in NAMES:
        r = [x for x in R if x['name'] == n and int(x['f_khz']) == f and x.get('status') == 'done']
        vals.append(r[0]['vds_series_max_V'] if r else 0)
    ax.bar(np.arange(len(NAMES)) + (j - 1.5) * w, vals, w, color=cols[j], label='%d kHz' % f)
ax.axhline(600, color='#d62728', lw=1)
ax.text(len(NAMES) - 0.55, 585, 'MOSFET rating 600 V', color='#d62728', ha='right', va='top', fontsize=7)
ax.set_xticks(range(len(NAMES)))
ax.set_xticklabels([l.replace(' (nominal)', '').replace('Transducer ', 'Trx ') for _, l in NAMES], rotation=30, ha='right')
ax.set_ylabel('Peak $V_{DS}$ (V)')
ax.set_ylim(0, 650)
ax.legend(frameon=False, ncol=4, loc='upper left', fontsize=7)
fig.tight_layout()
fig.savefig(OUT + 'plot_fullboard_vds.pdf')
plt.close(fig)
print('ok')
