"""Simulation LTspice de la coupure transducteur (pire cas : GATE et SHUTDOWN de l'ampli sans effet).

Chaine simulee : ampli 120 W (source de Thevenin 50 ohms, continu) -> interrupteur serie (2 x IPD60R360P7)
-> reseau LC adapte -> transducteur (modele de Butterworth-Van Dyke), avec la derivation amortie (R 4,7 ohms
+ 2 x IPD60R360P7), les delais de commande RC + diode et les pilotes isoles (retard 75 ns).

Hypotheses (non mesurees) : voir documentation/simulation_coupure_transducteur_20261104.md.
Usage : python hardware/tools/sim_coupure_transducteur_20261104.py   (Python avec numpy et matplotlib)
"""
import json, math, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from spice_raw import read as read_raw
from run_ltspice_20261103 import run as run_spice, ROOT

OUT = ROOT / 'hardware/simulation/ltspice/coupure_transducteur_20261104'
OUT.mkdir(parents=True, exist_ok=True)

F0 = 500e3
RS = 50.0
T0 = 80e-6                      # instant du blanking (apres etablissement du regime permanent)
TAIL = 80e-6
# transducteur (BVD) et reseau d'adaptation en L, calcules pour 50 ohms a 500 kHz
C0, CM, QM = 2e-9, 0.4e-9, 8.0
LM = 1 / ((2 * math.pi * F0) ** 2 * CM)
RM = 2 * math.pi * F0 * LM / QM
B0 = 2 * math.pi * F0 * C0
G = 1 / RM
QL = math.sqrt(RM / RS - 1)           # facteur de qualite du reseau en L
XS = QL * RS                          # reactance serie
BP = QL / RM                          # susceptance shunt totale
L_SER = XS / (2 * math.pi * F0)
C_SHUNT = (BP - B0) / (2 * math.pi * F0)

MODELS = """
.model IPD60 VDMOS(Vto=3.2 Kp=0.45 Lambda=0.001 Rd=0.06 Rs=0.03 Rg=1.5 Cgs=450p Cgdmax=250p Cgdmin=3p A=0.15
+ Cjo=1n M=0.6 Vj=0.7 Is=1e-12 Rb=0.1 N=1 tt=250n Vds=5000)
.model DBAT D(Is=1e-7 Rs=0.5 N=1 Cjo=10p Bv=30 Ibv=1e-4 Vj=0.4 M=0.45)
.model DTVS D(Is=1n Rs=7 N=1.1 BV=189 IBV=1m Cjo=120p)
"""


def deck(name, p_w=120.0, t_fault=T0, shunt=True, series='mos', fault=True, qm=QM):
    rm_eff = 2 * math.pi * F0 * LM / qm
    emf = 2 * math.sqrt(2 * p_w * RS)
    tend = T0 + TAIL + 3e-6
    blank = (f'PWL(0 3.3 {t_fault:.9g} 3.3 {t_fault + 5e-9:.9g} 0)' if fault else 'PWL(0 3.3 1 3.3)')
    if series == 'mos':
        ser = """M2 amp g_s ssrc ssrc IPD60
M3 trx g_s ssrc ssrc IPD60"""
    else:  # MOSFET serie en court-circuit permanent
        ser = "Rshort amp trx 0.7"
    h_cmd = "Bh cmdh 0 V=3.3*u(V(n_h)-1.65)" if shunt else "Bh cmdh 0 V=0"
    return f"""* {name}
.param emf={emf:.6g} f={F0:.6g}
Vamp src 0 SIN(0 {{emf}} {{f}} 0 0 0)
Rsrc src amp {RS}
Vblk blk 0 {blank}
* delai serie : ouverture rapide (diode), fermeture lente (RC)
Rs1 blk n_s 1k
Ds1 n_s blk DBAT
Cs1 n_s 0 330p
Bs cmds 0 V=3.3*u(V(n_s)-1.65)
* delai derivation
Binv blkn 0 V=3.3*u(1.65-delay(V(blk),4n))
Rh1 blkn n_h 1k
Dh1 n_h blkn DBAT
Ch1 n_h 0 330p
{h_cmd}
* pilotes isoles (retard 75 ns, 15 V, sortie 2 ohms)
Bds gsi ssrc V=15*u(delay(V(cmds),75n)-1.65)
Rods gsi gd_s 2
Rgs gd_s g_s 4.7
Rpds g_s ssrc 100k
Bdh ghi hsrc V=15*u(delay(V(cmdh),75n)-1.65)
Rodh ghi gd_h 2
Rgh gd_h g_h 4.7
Rpdh g_h hsrc 100k
Rleak1 ssrc 0 100Meg
Rleak2 hsrc 0 100Meg
* interrupteur serie
{ser}
* derivation amortie
Rdamp trx shd 4.7
M4 shd g_h hsrc hsrc IPD60
M5 0 g_h hsrc hsrc IPD60
* TVS bidirectionnelle
Dt1 trx mid DTVS
Dt2 0 mid DTVS
* reseau d'adaptation et transducteur
Lser trx nl {L_SER:.6g} Rser=0.1
Csh nl 0 {C_SHUNT:.6g}
C0 nl 0 {C0:.6g}
Rm nl nm1 {rm_eff:.6g}
Lmot nm1 nm2 {LM:.6g}
Cmot nm2 0 {CM:.6g}
{MODELS}
.options plotwinsize=0
.tran 0 {tend:.9g} 0 2n
.end
"""


def run_case(name, **kw):
    path = OUT / f'{name}.cir'
    path.write_text(deck(name, **kw), encoding='utf8')
    r = run_spice(path, timeout=900)
    if not r['completed']:
        raise RuntimeError(f'{name}: {r}')
    return read_raw(path.with_suffix('.raw')), r


def env(t, x, win=2e-6, step=0.25e-6):
    ts = np.arange(t[0] + win, t[-1], step)
    out = np.array([np.max(np.abs(x[(t >= tt - win) & (t <= tt)])) for tt in ts])
    return ts - win / 2, out


def analyse(d, t_fault, label, rm=RM):
    t = d['time']
    ug = np.arange(t[0], t[-1], 2e-9)
    g = {k: np.interp(ug, t, v) for k, v in d.items() if k != 'time' and v.shape == t.shape}
    im = g['i(rm)']
    pre = (ug > t_fault - 20e-6) & (ug < t_fault - 1e-6)
    ms_ss = float(np.mean(im[pre] ** 2))
    p_rm = ms_ss * rm
    te, ee = env(ug, im)
    a_ss = float(np.median(ee[(te > t_fault - 20e-6) & (te < t_fault - 2e-6)]))
    after = te > t_fault
    def cross(frac):
        idx = np.where(after & (ee < frac * a_ss))[0]
        return float(te[idx[0]] - t_fault) if len(idx) else None
    post = ug >= t_fault
    t_eq = float(np.trapezoid(im[post] ** 2, ug[post]) / ms_ss)
    vs = g['v(ssrc)']; vh = g['v(hsrc)']
    vgs_s = g['v(g_s)'] - vs
    vgs_h = g['v(g_h)'] - vh
    def first(mask):
        idx = np.where(mask & (ug >= t_fault))[0]
        return float(ug[idx[0]] - t_fault) if len(idx) else None
    t_open = first(vgs_s < 5.0)
    t_close = first(vgs_h > 5.0)
    both = (vgs_s > 5.0) & (vgs_h > 5.0)
    overlap = float(np.sum(both) * 2e-9)
    wmask = ug >= t_fault - 10e-6

    def pk(x, nd=1):
        return round(float(np.max(np.abs(x[wmask]))), nd)

    res = dict(
        cas=label, p_transducteur_regime_permanent_W=round(p_rm, 1),
        t_ouverture_serie_ns=None if t_open is None else round(t_open * 1e9),
        t_fermeture_derivation_ns=None if t_close is None else round(t_close * 1e9),
        chevauchement_serie_derivation_ns=round(overlap * 1e9),
        t_pression_10pct_us=None if cross(0.1) is None else round(cross(0.1) * 1e6, 2),
        t_pression_1pct_us=None if cross(0.01) is None else round(cross(0.01) * 1e6, 2),
        t_equivalent_pleine_puissance_us=round(t_eq * 1e6, 2),
        pic_vds_serie_A_V=pk(g['v(amp)'] - vs),
        pic_vds_serie_B_V=pk(g['v(trx)'] - vs),
        pic_id_serie_A_A=pk(g.get('id(m2)', np.zeros_like(ug)), 2),
        pic_id_derivation_A=pk(g.get('id(m4)', np.zeros_like(ug)), 2),
        pic_v_noeud_ampli_V=pk(g['v(amp)']),
        pic_v_borne_transducteur_V=pk(g['v(nl)']),
        pic_v_ligne_apres_interrupteur_V=pk(g['v(trx)']),
        energie_Rdamp_mJ=round(float(np.trapezoid((g['i(rdamp)'] ** 2 * 4.7)[post], ug[post])) * 1e3, 3),
    )
    return res, (te, ee / a_ss), (ug, g)


def main():
    results = []
    curves = {}
    raw = {}
    # 1. regime permanent sans defaut
    d, _ = run_case('A_nominal_120W', fault=False)
    r, c, gg = analyse(d, T0, 'A nominal, sans blanking')
    results.append(r)
    # 2. blanking a quatre phases de la porteuse, ampli a 120 W
    for ph in (0.0, 0.5e-6, 1.0e-6, 1.5e-6):
        tf = T0 + ph
        d, _ = run_case(f'B_protege_ph{int(ph * 1e9)}ns', t_fault=tf)
        r, c, gg = analyse(d, tf, f'B protege, phase {ph * 1e6:.1f} us')
        results.append(r)
        curves[f'B ph={ph * 1e6:.1f}us'] = (c[0] - tf, c[1])
        raw[f'B{int(ph * 1e9)}'] = (gg[0] - tf, {k: gg[1][k] for k in ('v(amp)', 'v(trx)', 'v(nl)', 'i(rm)', 'v(g_s)', 'v(g_h)', 'v(ssrc)', 'v(hsrc)')})
    # 3. sans derivation (serie seul)
    d, _ = run_case('C_sans_derivation', shunt=False)
    r, c, gg = analyse(d, T0, 'C serie seul, sans derivation')
    results.append(r)
    curves['C sans derivation'] = (c[0] - T0, c[1])
    # 4. 100 W
    d, _ = run_case('D_protege_100W', p_w=100.0)
    r, c, gg = analyse(d, T0, 'D protege, 100 W')
    results.append(r)
    # 5. MOSFET serie en court-circuit (defaut non couvert) : la derivation ferme sur l'ampli
    d, _ = run_case('E_serie_court_circuit', series='short')
    r, c, gg = analyse(d, T0, 'E MOSFET serie en court-circuit')
    results.append(r)
    curves['E serie en court-circuit'] = (c[0] - T0, c[1])
    # 6. balayage fin de la phase du defaut (pire cas de surtension de l'interrupteur)
    sweep = []
    for k in range(8):
        ph = k * 0.25e-6
        tf = T0 + ph
        d, _ = run_case(f'F_phase_{k}', t_fault=tf)
        r, c, gg = analyse(d, tf, f'F phase {ph * 1e6:.2f} us')
        sweep.append(dict(phase_us=ph * 1e6, vds_A=r['pic_vds_serie_A_V'], vds_B=r['pic_vds_serie_B_V'],
                          id_der=r['pic_id_derivation_A'], t_eq_us=r['t_equivalent_pleine_puissance_us'],
                          v_borne=r['pic_v_borne_transducteur_V']))
    # 7. sensibilite au facteur de qualite mecanique du transducteur
    qsweep = []
    for q in (4.0, 16.0, 30.0):
        d, _ = run_case(f'G_qm_{int(q)}', qm=q)
        rm_q = 2 * math.pi * F0 * LM / q
        r, c, gg = analyse(d, T0, f'G Qm={q}', rm=rm_q)
        qsweep.append(dict(qm=q, t_10pct_us=r['t_pression_10pct_us'], t_1pct_us=r['t_pression_1pct_us'],
                           t_eq_us=r['t_equivalent_pleine_puissance_us'], p_W=r['p_transducteur_regime_permanent_W']))
    (OUT / 'resultats.json').write_text(json.dumps(dict(
        hypotheses=dict(f0_hz=F0, rs_ohm=RS, c0_nF=C0 * 1e9, cm_nF=CM * 1e9, lm_uH=LM * 1e6, rm_ohm=RM, qm=QM,
                        l_serie_uH=L_SER * 1e6, c_shunt_nF=C_SHUNT * 1e9),
        cas=results, balayage_phase=sweep, balayage_qm=qsweep), indent=1, ensure_ascii=False), encoding='utf8')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(2, 1, figsize=(10, 9))
    for k, (tt, ee) in curves.items():
        ax[0].plot(tt * 1e6, 20 * np.log10(np.maximum(ee, 1e-4)), label=k)
    ax[0].axhline(-20, color='gray', ls=':'); ax[0].axhline(-40, color='gray', ls=':')
    ax[0].set_xlim(-2, 40); ax[0].set_ylim(-80, 3)
    ax[0].set_xlabel('temps depuis le blanking (us)'); ax[0].set_ylabel('pression acoustique relative (dB)')
    ax[0].set_title('Extinction acoustique (courant du branche motionnel), ampli a 120 W continu')
    ax[0].legend(fontsize=8); ax[0].grid(alpha=.3)
    tt, gg = raw['B0']
    m = (tt > -0.5e-6) & (tt < 3e-6)
    ax[1].plot(tt[m] * 1e6, gg['v(g_s)'][m] - gg['v(ssrc)'][m], label='Vgs interrupteur serie')
    ax[1].plot(tt[m] * 1e6, gg['v(g_h)'][m] - gg['v(hsrc)'][m], label='Vgs derivation')
    ax[1].plot(tt[m] * 1e6, gg['v(nl)'][m] / 10, label='tension borne transducteur / 10')
    ax[1].set_xlabel('temps depuis le blanking (us)'); ax[1].set_ylabel('V'); ax[1].legend(fontsize=8); ax[1].grid(alpha=.3)
    ax[1].set_title('Sequence de commutation (phase 0)')
    fig.tight_layout(); fig.savefig(OUT / 'extinction_120W.png', dpi=120)
    print(json.dumps(dict(sweep=sweep, qsweep=qsweep), indent=1))


if __name__ == '__main__':
    main()
