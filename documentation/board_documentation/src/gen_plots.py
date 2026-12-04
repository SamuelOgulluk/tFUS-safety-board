"""Plots of the board documentation (vector PDF), computed from the schematic values."""
import json
import numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams.update({'font.size': 9, 'font.family': 'serif', 'axes.grid': True, 'grid.alpha': .3,
                     'axes.spines.top': False, 'axes.spines.right': False, 'figure.dpi': 150})
OUT = 'documentation/board_documentation/figures/'
B, R, G_, K, P = '#1f4e79', '#a61e1e', '#2e7d32', '#444444', '#8e5ea2'

# 1. fast thresholds vs DAC voltage
v = np.linspace(0, 2.5, 100)
hi, lo = 1.2826 + 0.4566 * v, 0.0758 + 0.4566 * v
fig, ax = plt.subplots(figsize=(5.6, 3.2))
ax.plot(v, hi, color=B, label=r'$V_{OV\_HI}$ (upper threshold)')
ax.plot(v, lo, color=R, label=r'$V_{OV\_LO}$ (lower threshold)')
ax.axhline(1.25, color=K, ls='--', lw=.9)
ax.text(1.55, 1.27, r'$V_{BIAS\_RF}$ = 1.25 V', fontsize=8)
ax.fill_between(v, lo, hi, color=B, alpha=.07)
ax.text(0.8, 0.9, 'no trip: signal stays inside the window', ha='center', fontsize=8, color=B)
ax.set_xlabel('DAC output voltage (V)')
ax.set_ylabel('Comparator threshold (V)')
ax.legend(loc='upper left', frameon=False, fontsize=8)
ax.set_xlim(0, 2.5)
fig.tight_layout(); fig.savefig(OUT + 'plot_thresholds.pdf'); plt.close(fig)

# 2. supervisor windows
rows = [
    ('+12 V input', 0, 16, [(9.9, 'UV 9.9', R), (14.3, 'OV 14.3', R), (16, 'PTC max 16', K)], 12, (9.0, 14.5)),
    ('+6.5 V rail', 5, 8, [(7.19, 'eFuse OVLO 7.19', R)], 6.5, (6.0, 7.0)),
    ('+5 V rail', 4, 6, [(4.46, 'U18 4.46', K), (4.80, 'UV 4.80', R), (5.18, 'OV 5.18', R), (5.28, 'eFuse 5.28', K)], 5.0, (4.75, 5.25)),
    ('+3.3 V rail', 2.5, 4, [(2.97, 'U44 2.97', R), (3.66, 'eFuse OVLO 3.66', K)], 3.3, (3.0, 3.55)),
]
_SUP = json.load(open('hardware/simulation/results/tolerances_20261124/results.json'))['supervisors']
_KEY = {'+12 V input': '+12 V', '+6.5 V rail': '+6.5 V', '+5 V rail': '+5 V', '+3.3 V rail': '+3.3 V'}
fig, axs = plt.subplots(4, 1, figsize=(6.4, 3.5))
for ax, (n, a, b, th, nom, fw) in zip(axs, rows):
    ax.set_xlim(a, b); ax.set_ylim(0, 1); ax.set_yticks([]); ax.grid(False)
    ax.axvspan(fw[0], fw[1], color=G_, alpha=.15)
    _sp = _SUP[_KEY[n]]['rail']
    ax.axvspan(_sp['min'], _sp['max'], ymin=.62, ymax=.95, color=G_, alpha=.75)
    ax.axvline(nom, color=G_, lw=1.6)
    for i, (x, t_, c) in enumerate(th):
        ax.axvline(x, color=c, lw=1.2, ls='--')
        ax.text(x, .08 + .42 * (i % 2), t_, fontsize=7, color=c, ha='center', bbox=dict(fc='white', ec='none', pad=.5))
    ax.set_ylabel(n, rotation=0, ha='right', va='center', fontsize=8)
    ax.spines['left'].set_visible(False)
axs[0].set_title('Hardware thresholds (dashed), firmware windows (light band) and rail spread with tolerances (dark bar)', fontsize=8)
axs[-1].set_xlabel('Voltage (V); the horizontal axis differs for each rail')
fig.tight_layout(); fig.savefig(OUT + 'plot_windows.pdf'); plt.close(fig)

# 3. cut-off timing (LTspice simulation, 12 Nov 2026)
t0, t1 = -300, 2200
t = np.linspace(t0, t1, 3000)


def tr(edges, v0):
    y = np.full_like(t, v0)
    for e, lvl in edges:
        y[t >= e] = lvl
    return y


def timing(sig, xlabel, title, name):
    fig, axs = plt.subplots(4, 1, figsize=(6.4, 4.4), sharex=True)
    for ax, (n, ed, v0, note) in zip(axs, sig):
        ax.step(t, tr(ed, v0), where='post', color=B, lw=1.4)
        ax.set_ylim(-.2, 1.3); ax.set_yticks([0, 1]); ax.set_yticklabels(['off/low', 'on/high'], fontsize=7)
        ax.set_ylabel(n, rotation=0, ha='right', va='center', fontsize=8)
        ax.text(t1, .5, note, ha='right', fontsize=7, va='center', color=K)
    axs[-1].set_xlabel(xlabel)
    fig.suptitle(title, fontsize=9)
    fig.tight_layout(); fig.savefig(OUT + name); plt.close(fig)


import json
_J = json.load(open('hardware/simulation/results/tolerances_20261124/results.json'))
_FIT = 'C182 = 1.2 nF, C184 = 3.3 nF, C198 = 3.3 nF (fitted)'
_R, _C = _J['cutoff'][_FIT], _J['cutoff_corners'][_FIT]
T0 = 8.0   # us: Blanking rises (resume) at this position of the common axis
rows = [('Blanking', None, None, None),
        ('Dummy load switch', 'dummy_close', 'dummy_open', (0, 1)),
        ('Series switch', 'series_open', 'series_close', (1, 0)),
        ('Shunt switch', 'shunt_close', 'shunt_open', (0, 1))]
fig, axs = plt.subplots(4, 1, figsize=(7.0, 5.4), sharex=True)
xs = np.linspace(-1.0, 12.5, 4000)
for ax, (name, ev_cut, ev_res, st) in zip(axs, rows):
    ax.set_ylim(-.25, 1.35); ax.set_yticks([0, 1]); ax.set_yticklabels(['off/low', 'on/high'], fontsize=7)
    ax.set_ylabel(name, rotation=0, ha='right', va='center', fontsize=8)
    if name == 'Blanking':
        y = np.where((xs >= 0) & (xs < T0), 0, 1)
        ax.step(xs, y, where='post', color=B, lw=1.5)
        ax.text(0.1, .5, 'falls', fontsize=7, color=K); ax.text(T0 + .1, .5, 'rises', fontsize=7, color=K)
        continue
    tc, tr_ = _R[ev_cut]['mean'] / 1000, T0 + _R[ev_res]['mean'] / 1000
    v0, v1 = st
    y = np.where(xs < tc, v0, np.where(xs < T0, v1, np.where(xs < tr_, v1, v0)))
    ax.step(xs, y, where='post', color=B, lw=1.5)
    for ev, off in ((ev_cut, 0.0), (ev_res, T0)):
        lo, hi = _R[ev]['p001'] / 1000 + off, _R[ev]['p999'] / 1000 + off
        c_lo, c_hi = _C['ev_min_ns'][ev] / 1000 + off, _C['ev_max_ns'][ev] / 1000 + off
        ax.axvspan(lo, hi, color=R, alpha=.22, lw=0)                              # 0.1 to 99.9 % of 200 000 boards
        ax.hlines(1.2, c_lo, c_hi, color=K, lw=1.1); ax.vlines([c_lo, c_hi], 1.12, 1.28, color=K, lw=1.1)   # extreme corners
        ax.text((lo + hi) / 2, -.15, '%.2f–%.2f µs' % (lo - off, hi - off), fontsize=6.3, ha='center', va='center', color=R)
axs[-1].set_xlabel('Time (µs): cut-off at t = 0, resume at t = %.0f µs (same axis)' % T0)
axs[0].set_title('Mean (blue), 0.1-99.9 % of 200 000 boards (red), extreme corners (black)', fontsize=8)
for ax in axs:
    ax.axvline(0, color='gray', lw=.5, ls=':'); ax.axvline(T0, color='gray', lw=.5, ls=':')
fig.tight_layout(); fig.savefig(OUT + 'plot_sequence.pdf'); plt.close(fig)

# 4. watchdog window
fig, ax = plt.subplots(figsize=(6.2, 2.1))
ax.axvspan(2.22, 9.35, color=G_, alpha=.2)
ax.text(5.8, .8, 'valid kick window: 2.22 to 9.35 ms', ha='center', fontsize=8, color=G_)
ax.axvspan(0, 2.22, color=R, alpha=.12); ax.text(1.1, .8, 'too early', ha='center', fontsize=7, color=R)
ax.axvspan(9.35, 12.65, color=R, alpha=.12); ax.text(11, .8, 'too late:\nWD_OK low', ha='center', fontsize=7, color=R, va='center')
ax.annotate('', xy=(4, .25), xytext=(0, .25), arrowprops=dict(arrowstyle='<->', color=B, lw=.8))
ax.text(2, .33, 'firmware period 4 ms', fontsize=7, color=B, ha='center')
ax.set_xlim(0, 12.65); ax.set_ylim(0, 1); ax.set_yticks([]); ax.grid(False)
ax.set_xlabel('Time between two falling edges of WD (ms)')
fig.tight_layout(); fig.savefig(OUT + 'plot_watchdog.pdf'); plt.close(fig)

# 5. RC filters
f = np.logspace(1, 8, 600)


def lp(r, c):
    return 1 / np.sqrt(1 + (2 * np.pi * f * r * c) ** 2)


def hp(r, c):
    x = 2 * np.pi * f * r * c
    return x / np.sqrt(1 + x * x)


fig, ax = plt.subplots(figsize=(5.8, 3.3))
for n, y, c in [('RF input high-pass (12.5 kohm, 100 nF)', hp(12.49e3, 100e-9), B),
                ('Threshold readback R42/C68 (1 kohm, 100 nF)', lp(1e3, 100e-9), R),
                ('ADC input R40/C66 (100 ohm, 1 nF)', lp(100, 1e-9), G_),
                ('TRX_CUT_OK filter R185/C189 (47 kohm, 4.7 nF)', lp(47e3, 4.7e-9), P),
                ('Manual arm debounce R124/C126 (22 kohm, 1 uF)', lp(22e3, 1e-6), K)]:
    ax.semilogx(f, 20 * np.log10(y), label=n, color=c, lw=1.2)
ax.set_ylim(-40, 3); ax.set_xlim(10, 1e8); ax.axhline(-3, color='gray', lw=.6, ls=':')
ax.set_xlabel('Frequency (Hz)'); ax.set_ylabel('Gain (dB)')
ax.legend(fontsize=6.3, frameon=False, loc='lower center')
fig.tight_layout(); fig.savefig(OUT + 'plot_filters.pdf'); plt.close(fig)

# 6. rail monitor
fig, ax = plt.subplots(figsize=(5.6, 3.2))
for name, rh, rl, lo_, hi_, c in (('+12 V (47k/10k)', 47, 10, 9.0, 14.5, B), ('+6.5 V (22k/10k)', 22, 10, 6.0, 7.0, R),
                                  ('+5 V (10k/10k)', 10, 10, 4.75, 5.25, G_), ('+3.3 V (10k/10k)', 10, 10, 3.0, 3.55, P)):
    x = np.linspace(0, 16, 200); k = rl / (rh + rl)
    ax.plot(x, x * k, color=c, label=name, lw=1.2)
    ax.plot([lo_, hi_], [lo_ * k, hi_ * k], color=c, lw=4, alpha=.45)
ax.axhline(3.3, color='k', ls='--', lw=.8); ax.text(0.2, 3.36, 'MCU ADC full scale (3.3 V)', fontsize=7)
ax.set_xlim(0, 16); ax.set_ylim(0, 3.6)
ax.set_xlabel('Rail voltage (V)'); ax.set_ylabel('Voltage at the MCU pin (V)')
ax.legend(fontsize=7, frameon=False, loc='upper left', bbox_to_anchor=(0, .92))
ax.text(15.8, .15, 'thick segment = firmware window', fontsize=7, ha='right')
fig.tight_layout(); fig.savefig(OUT + 'plot_rail_monitor.pdf'); plt.close(fig)
print('plots ok')

# 7. current limits per rail
rows = [
    ('+12 V input', 0, 2.6, [(1.1, 'PTC hold 1.1', K), (2.2, 'PTC trip 2.2', R)], None),
    ('+6.5 V rail', 0, 1.1, [(0.60, 'eFuse U83 0.60', R), (1.0, 'U80 rating 1.0', K)], 'U83 +6.5 V'),
    ('+5 V rail', 0, 1.1, [(0.51, 'eFuse U84 0.51', R)], 'U84 +5 V'),
    ('+3.3 V rail', 0, 1.1, [(0.25, 'eFuse U85 0.25', R), (0.5, 'U1 rating 0.5', K)], 'U85 +3.3 V'),
]
_LIM = json.load(open('hardware/simulation/results/tolerances_20261124/results.json'))['efuse_limits_A']
_CUR = json.load(open('hardware/simulation/results/tolerances_20261124/currents.json'))['rails']
fig, axs = plt.subplots(4, 1, figsize=(6.4, 3.5))
for ax, (n, a, b, th, key) in zip(axs, rows):
    ax.set_xlim(a, b); ax.set_ylim(0, 1); ax.set_yticks([]); ax.grid(False)
    low = _LIM[key]['min'] if key else min(x for x, _, c in th if c == R)
    ax.axvspan(a, low, color=G_, alpha=.12)
    if key:   # spread of the eFuse limit with resistor and device tolerances
        ax.axvspan(_LIM[key]['min'], _LIM[key]['max'], color=R, alpha=.13)
    em, idle = _CUR[n]['emission'], _CUR[n]['idle']
    ax.axvspan(em['p001'], em['p999'], ymin=.62, ymax=.95, color=G_, alpha=.75)
    ax.axvspan(idle['p001'], idle['p999'], ymin=.44, ymax=.58, color=G_, alpha=.35)
    ax.plot([em['nom'], em['nom']], [0, 1], color=G_, lw=1.6)
    for i, (x, t_, c) in enumerate(th):
        ax.axvline(x, color=c, lw=1.2, ls='--')
        ax.text(x, .08 + .34 * (i % 2), t_, fontsize=7, color=c, ha='center', bbox=dict(fc='white', ec='none', pad=.5))
    ax.set_ylabel(n, rotation=0, ha='right', va='center', fontsize=8)
    ax.spines['left'].set_visible(False)
axs[0].set_title('Limits (dashed, pink: eFuse spread) and simulated load (dark: emission, light: idle)', fontsize=8)
axs[-1].set_xlabel('Current (A); the horizontal axis of the 12 V input differs')
fig.tight_layout(); fig.savefig(OUT + 'plot_currents.pdf'); plt.close(fig)


# 6. stop order on a logarithmic time axis
_so = _R['series_open']
so_lo, so_hi = _so['p001'] / 1000, _so['p999'] / 1000      # us
steps = [('1  RF gated off', 'GATE AND gate (T1)', 0.05, 0.65, None, 'RF at 10 % after 0.5 µs, GATE fall 0.15 µs (typ.)', B),
         ('2  Transducer isolated', 'series switch opens, shunt closes (C)', so_lo, so_hi, None, 'series open after %.2f to %.2f µs' % (so_lo, so_hi), G_),
         ('3  Amplifier shutdown', 'PhotoMOS U4 (T2)', 110, 1000, 110, 'turn-off 0.11 ms typ., 1 ms max.', P),
         ('4  Supply removed', 'PhotoMOS U106, contactor (S1)', 1e4, 1e5, None, 'after more than 10 ms, only if 5 V, watchdog or MCU request is lost', R)]
fig, ax = plt.subplots(figsize=(7.0, 3.0))
for i, (name, how, t0, t1, typ, note, col) in enumerate(steps):
    y = len(steps) - 1 - i
    if i == 0:
        ax.plot([0.05, 0.65], [y, y], color=col, lw=7, solid_capstyle='butt')
    else:
        ax.plot([t0, t1], [y, y], color=col, lw=7, solid_capstyle='butt', alpha=.9)
    if typ:
        ax.plot([typ], [y], marker='|', color='black', ms=13, mew=2)
    if i == 3:
        ax.annotate('', xy=(1.5e5, y), xytext=(1e5, y), arrowprops=dict(arrowstyle='->', color=col, lw=1.2))
    if i < 3:
        ax.text(t0 * 0.8, y + .3, name + ': ' + how, fontsize=7.5, ha='left', va='bottom', color=col)
        ax.text(t1 * 1.3, y - .12, note, fontsize=6.8, ha='left', va='center', color=K)
    else:
        ax.text(2.8e5, y + .3, name + ': ' + how, fontsize=7.5, ha='right', va='bottom', color=col)
        ax.text(2.8e5, y - .3, 'after more than 10 ms; only if 5 V, the watchdog\nor the MCU contactor request is lost', fontsize=6.8, ha='right', va='top', color=K)
ax.set_xscale('log'); ax.set_xlim(0.03, 3e5); ax.set_ylim(-1.0, 3.8); ax.set_yticks([])
ax.set_xticks([0.1, 1, 10, 100, 1e3, 1e4, 1e5]); ax.set_xticklabels(['0.1 µs', '1 µs', '10 µs', '100 µs', '1 ms', '10 ms', '100 ms'])
ax.grid(axis='y', visible=False); ax.spines['left'].set_visible(False)
ax.set_xlabel('Time after the stop event (log scale)')
fig.tight_layout(); fig.savefig(OUT + 'plot_stop_order.pdf'); plt.close(fig)
