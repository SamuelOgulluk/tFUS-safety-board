"""New cut-off timing capacitors (C182 1.2 nF, C184 3.3 nF, C198 3.3 nF), per-event corner bounds, merged sequence figure."""
import re

# ------------------------------------------------------------------ simulation script
p = 'hardware/simulation/simulations_20261124/run_tolerances.py'
t = open(p, encoding='utf8').read()
a = t.index('variants = {')
b = t.index('}', a) + 1
t = t[:a] + """variants = {'C182 = 1.5 nF, C184 = 2.2 nF, C198 = 2.2 nF': (1.5e-9, 2.2e-9, 2.2e-9),
            'C182 = 1.0 nF, C184 = 2.2 nF, C198 = 2.2 nF': (1.0e-9, 2.2e-9, 2.2e-9),
            'C182 = 1.2 nF, C184 = 3.3 nF, C198 = 3.3 nF (fitted)': (1.2e-9, 3.3e-9, 3.3e-9)}""" + t[b:]
t = t.replace("cur = cutoff(*variants['C182 = 1.5 nF, C184 = 2.2 nF'])", "cur = cutoff(*variants['C182 = 1.5 nF, C184 = 2.2 nF, C198 = 2.2 nF'])")
t = t.replace("optB = cutoff(*variants['C182 = 1.0 nF, C184 = 2.2 nF (fitted)'])", "optB = cutoff(*variants['C182 = 1.2 nF, C184 = 3.3 nF, C198 = 3.3 nF (fitted)'])")
t = t.replace("(ax[0], cur, 'C182 = 1.5 nF'), (ax[1], optB, 'C182 = 1.0 nF (fitted)')", "(ax[0], cur, 'C182 = 1.5 nF, C184 = 2.2 nF'), (ax[1], optB, 'C182 = 1.2 nF, C184 = 3.3 nF (fitted)')")
i = t.index('def corners(')
j = t.index("R_['cutoff_corners']")
newfn = '''def corners(C182, C184, C198):
    names = ('dummy_close', 'series_open', 'shunt_close', 'shunt_open', 'series_close', 'dummy_open')
    ev_min = {n: 1e9 for n in names}
    ev_max = {n: 0.0 for n in names}
    out = dict(gap_cut=1e9, gap_resume=1e9, gap_dummy=1e9, series_open_max=0, series_open_min=1e9, shunt_close_max=0, shunt_close_min=1e9)
    for r183, c182, r184, c184, r189, c198, vdd, vtp_hi, vtn_hi, vtp2_hi, ds, dh, dd, fd in itertools.product((.99, 1.01), (.95, 1.05), (.99, 1.01), (.95, 1.05), (.99, 1.01), (.95, 1.05), (3.135, 3.465), (0, 1), (0, 1), (0, 1), (60e-9, 130e-9), (60e-9, 130e-9), (60e-9, 130e-9), (40e-9, 140e-9)):
        f = (vdd - 3.0) / 1.5
        vtp = (1.48 + f * (2.19 - 1.48)) + vtp_hi * ((1.92 + f * (2.74 - 1.92)) - (1.48 + f * (2.19 - 1.48)))
        vtn = (0.89 + f * (1.51 - 0.89)) + vtn_hi * ((1.20 + f * (1.97 - 1.20)) - (0.89 + f * (1.51 - 0.89)))
        vtp2 = (1.50 + f * (2.16 - 1.50)) + vtp2_hi * ((1.87 + f * (2.74 - 1.87)) - (1.50 + f * (2.16 - 1.50)))
        t_dc = fd + dd
        t_so = 1e3 * r183 * C182 * c182 * math.log(vdd / vtn) + ds
        t_sc = 1e3 * r184 * C184 * c184 * math.log(vdd / (vdd - vtp)) + dh
        t_so2 = fd + dh
        t_sc2 = 1e3 * r183 * C182 * c182 * math.log(vdd / (vdd - vtp)) + ds
        t_do2 = 1e3 * r189 * C198 * c198 * math.log(vdd / (vdd - vtp2)) + dd
        for n, v in zip(names, (t_dc, t_so, t_sc, t_so2, t_sc2, t_do2)):
            ev_min[n] = min(ev_min[n], v)
            ev_max[n] = max(ev_max[n], v)
        out['gap_cut'] = min(out['gap_cut'], t_sc - t_so)
        out['gap_resume'] = min(out['gap_resume'], t_sc2 - t_so2)
        out['gap_dummy'] = min(out['gap_dummy'], t_do2 - t_sc2)
        out['series_open_max'] = max(out['series_open_max'], t_so); out['series_open_min'] = min(out['series_open_min'], t_so)
        out['shunt_close_max'] = max(out['shunt_close_max'], t_sc); out['shunt_close_min'] = min(out['shunt_close_min'], t_sc)
    res = {k: v * 1e9 for k, v in out.items()}
    res['ev_min_ns'] = {n: v * 1e9 for n, v in ev_min.items()}
    res['ev_max_ns'] = {n: v * 1e9 for n, v in ev_max.items()}
    return res


'''
t = t[:i] + newfn + t[j:]
open(p, 'w', encoding='utf8').write(t)

# ------------------------------------------------------------------ plots: merged sequence figure
p = 'documentation/board_documentation/src/gen_plots.py'
t = open(p, encoding='utf8').read()
a = t.index("import json\n_R = json.load")
b = t.index("# 4. watchdog window")
fig = r'''import json
_J = json.load(open('hardware/simulation/simulations_20261124/results.json'))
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
        ax.text((lo + hi) / 2, -.15, '%.2f--%.2f us' % (lo - off, hi - off), fontsize=6.3, ha='center', va='center', color=R)
axs[-1].set_xlabel('Time (us): cut-off at t = 0, resume at t = %.0f us (same axis)' % T0)
axs[0].set_title('Switching sequence with tolerances: mean (blue), 0.1--99.9 %% of 200 000 boards (red band), extreme corners (black bar)', fontsize=8)
for ax in axs:
    ax.axvline(0, color='gray', lw=.5, ls=':'); ax.axvline(T0, color='gray', lw=.5, ls=':')
fig.tight_layout(); fig.savefig(OUT + 'plot_sequence.pdf'); plt.close(fig)

'''
t = t[:a] + fig + t[b:]
open(p, 'w', encoding='utf8').write(t)

# ------------------------------------------------------------------ gen_sim_tex
p = 'documentation/board_documentation/src/gen_sim_tex.py'
t = open(p, encoding='utf8').read()
t = t.replace("FIT = 'C182 = 1.0 nF, C184 = 2.2 nF (fitted)'", "FIT = 'C182 = 1.2 nF, C184 = 3.3 nF, C198 = 3.3 nF (fitted)'")
t = t.replace("OLD = 'C182 = 1.5 nF, C184 = 2.2 nF'", "OLD = 'C182 = 1.5 nF, C184 = 2.2 nF, C198 = 2.2 nF'")
t = t.replace("for the fitted C182 = 1.0~nF (right)", "for the fitted C182 = 1.2~nF, C184 = 3.3~nF (right)")
t = t.replace("With the fitted C182 = 1.0~nF:", "With the fitted C182 = 1.2~nF, C184 = 3.3~nF, C198 = 3.3~nF:")
k = t.index("If the bench shows less margin than needed")
e = t.index("''' )", k) if "''' )" in t[k:] else None
print('k', k, 'e', e)
open(p, 'w', encoding='utf8').write(t)
print('ok')
