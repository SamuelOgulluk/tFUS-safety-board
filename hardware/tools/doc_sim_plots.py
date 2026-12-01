import sys, numpy as np, pathlib
sys.path.insert(0, 'hardware/tools')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from spice_raw import read
S = pathlib.Path('hardware/simulation/ltspice')
O = pathlib.Path('documentation/documentation_carte/images'); O.mkdir(exist_ok=True, parents=True)
plt.rcParams.update({'font.size': 9, 'axes.grid': True, 'grid.alpha': .3})

def seq():
    fig, ax = plt.subplots(2, 2, figsize=(11, 6.2), sharey='row')
    for j, (name, lab) in enumerate((('actuel_descente_lente', 'AVANT (C182 330 pF, D5 monte)'), ('propose_descente_lente', 'APRES (C182 1,5 nF, D5 non monte) - applique'))):
        d = read(S / f'sequence_blanking_20261112/{name}.raw')
        t = d['time'] * 1e6
        sig = {'Blanking': d['v(blk)'] / 3.3, 'Vgs serie': (d['v(g_s)'] - d['v(ssrc)']) / 15, 'Vgs derivation': (d['v(g_h)'] - d['v(hsrc)']) / 15,
               'Vgs charge fictive': (d['v(g_d)'] - d['v(dsrc)']) / 15, 'Enveloppe RF': d['v(env)']}
        for i, (lo, hi, ttl) in enumerate(((29.8, 33.2, 'Coupure (Blanking tombe)'), (59.8, 63.2, 'Reprise (Blanking remonte)'))):
            a = ax[i][j]
            for k, v in sig.items():
                a.plot(t, v, label=k, lw=1.6 if k != 'Blanking' else 1.2, ls='--' if k == 'Blanking' else '-')
            a.set_xlim(lo, hi); a.set_ylim(-0.05, 1.1)
            a.set_title(f'{lab}\n{ttl}', fontsize=9)
            if i == 1: a.set_xlabel('temps (us)')
            if j == 0: a.set_ylabel('niveau normalise')
    ax[0][0].legend(fontsize=7, loc='center right')
    fig.tight_layout(); fig.savefig(O / 'sim_sequence_blanking.png', dpi=130); plt.close(fig)

def tr():
    fig, ax = plt.subplots(2, 2, figsize=(11, 6.2))
    cases = (('gear_nominal_5V_100us', 'Nominal : 5 V, CTR 3'), ('gear_pire_2V4_ctr0.7_100us', 'Pire cas : 2,4 V, CTR 0,7'))
    for j, (n, lab) in enumerate(cases):
        d = read(S / f'entree_tr_20261112/{n}.raw')
        t = (d['time'] - 20e-6) * 1e6
        for i, (lo, hi) in enumerate(((-2, 12), (95, 150))):
            a = ax[i][j]
            a.plot(t, d['v(tr_src)'], label='TR (source TTL)', lw=1.5)
            a.plot(t, d['v(c)'], label='collecteur U102', lw=1.2)
            a.plot(t, d['v(tr_in)'], label='TR_IN (PB6)', lw=1.8)
            a.axhline(2.31, color='gray', ls=':', lw=1); a.set_xlim(lo, hi)
            a.set_title(f'{lab} - {"front montant" if i == 0 else "front descendant"}', fontsize=9)
            if i == 1: a.set_xlabel('temps (us)')
            a.set_ylabel('V')
    ax[0][0].legend(fontsize=7, loc='center right')
    fig.tight_layout(); fig.savefig(O / 'sim_entree_tr.png', dpi=130); plt.close(fig)

seq(); tr(); print('ok')
