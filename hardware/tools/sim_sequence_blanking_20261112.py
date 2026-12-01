"""Sequence de coupure : blanking d'abord, puis bascule de charge (recommandation Tomco du 12/11/2026).

Compare la carte actuelle (D5 present, C182 = 330 pF, C184 = 330 pF, C198 = 1 nF) a la proposition
(D5 non monte, C182 = 1,5 nF, C184 = 2,2 nF, C198 = 2,2 nF).

Modele : ampli 120 W (Thevenin 50 ohms, enveloppe RF commandee par la GATE selon le datasheet Tomco DS006697C),
interrupteur serie Q2/Q3, derivation amortie Q4/Q5 + R174, charge fictive Q7/Q8 (50 ohms), reseau LC et transducteur
(memes hypotheses que sim_coupure_transducteur_20261104.py). Les retards de pilote (75 ns), les seuils des portes (1,65 V)
et les resistances de grille sont des hypotheses, pas des mesures.
Usage : python hardware/tools/sim_sequence_blanking_20261112.py
"""
import json, math, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from spice_raw import read as read_raw
from run_ltspice_20261103 import run as run_spice, ROOT

OUT = ROOT / 'hardware/simulation/ltspice/sequence_blanking_20261112'
OUT.mkdir(parents=True, exist_ok=True)

F0, RS = 500e3, 50.0
C0, CM, QM = 2e-9, 0.4e-9, 8.0
LM = 1 / ((2 * math.pi * F0) ** 2 * CM)
RM = 2 * math.pi * F0 * LM / QM
B0 = 2 * math.pi * F0 * C0
QL = math.sqrt(RM / RS - 1)
L_SER = QL * RS / (2 * math.pi * F0)
C_SHUNT = (QL / RM - B0) / (2 * math.pi * F0)
EMF = 2 * math.sqrt(2 * 120.0 * RS)

T_B = 30e-6      # Blanking tombe
T_U = 60e-6      # Blanking remonte (reprise)
T_END = 75e-6

MODELS = """
.model IPD60 VDMOS(Vto=3.2 Kp=0.45 Lambda=0.001 Rd=0.06 Rs=0.03 Rg=1.5 Cgs=450p Cgdmax=250p Cgdmin=3p A=0.15
+ Cjo=1n M=0.6 Vj=0.7 Is=1e-12 Rb=0.1 N=1 tt=250n Vds=5000)
.model DBAT D(Is=1e-7 Rs=0.5 N=1 Cjo=10p Bv=30 Ibv=1e-4 Vj=0.4 M=0.45)
.model DTVS D(Is=1n Rs=7 N=1.1 BV=189 IBV=1m Cjo=120p)
"""

# enveloppe RF de l'ampli apres un front de GATE (hypotheses tirees du datasheet : delai 150 ns, descente 100 ns ;
# ou 10 % a 500 ns ; montee apres 300 ns de delai et 200 ns de front)
FALL = {'rapide': (50e-9, 250e-9), 'lente': (20e-9, 560e-9)}     # debut, fin de la descente apres le front
RISE = (150e-9, 450e-9)                                           # debut, fin de la montee apres le front


def deck(name, cfg, fall):
    f0, f1 = FALL[fall]
    r0, r1 = RISE
    env = (f'PWL(0 1 {T_B + f0:.9g} 1 {T_B + f1:.9g} 0 {T_U + r0:.9g} 0 {T_U + r1:.9g} 1)')
    blank = f'PWL(0 3.3 {T_B:.9g} 3.3 {T_B + 5e-9:.9g} 0 {T_U:.9g} 0 {T_U + 5e-9:.9g} 3.3)'
    ds1 = 'Ds1 n_s blk DBAT' if cfg['d5'] else '* D5 non monte'
    return f"""* {name}
.param emf={EMF:.6g} f={F0:.6g}
Venv env 0 {env}
Bamp src 0 V=V(env)*{{emf}}*sin(2*pi*{{f}}*time)
Rsrc src amp {RS}
Vblk blk 0 {blank}
* commande serie : R183 / D5 / C182
Rs1 blk n_s 1k
{ds1}
Cs1 n_s 0 {cfg['cs']}
Bs cmds 0 V=3.3*u(V(n_s)-1.65)
* commande derivation : /Blanking, R184 / D6 / C184
Binv blkn 0 V=3.3*u(1.65-delay(V(blk),4n))
Rh1 blkn n_h 1k
Dh1 n_h blkn DBAT
Ch1 n_h 0 {cfg['ch']}
Bh cmdh 0 V=3.3*u(V(n_h)-1.65)
* commande charge fictive : R189 / D12 / C198 puis inverseur U101
Rd1 blk n_d 1k
Dd1 n_d blk DBAT
Cd1 n_d 0 {cfg['cd']}
Bdm cmdd 0 V=3.3*u(1.65-V(n_d))
* pilotes isoles (retard 75 ns, 15 V, 2 ohms) et resistances de grille 4,7 ohms
Bds gsi ssrc V=15*u(delay(V(cmds),75n)-1.65)
Rods gsi gd_s 2
Rgs gd_s g_s 4.7
Rpds g_s ssrc 100k
Bdh ghi hsrc V=15*u(delay(V(cmdh),75n)-1.65)
Rodh ghi gd_h 2
Rgh gd_h g_h 4.7
Rpdh g_h hsrc 100k
Bdd gdi dsrc V=15*u(delay(V(cmdd),75n)-1.65)
Rodd gdi gd_d 2
Rgd gd_d g_d 4.7
Rpdd g_d dsrc 100k
Rleak1 ssrc 0 100Meg
Rleak2 hsrc 0 100Meg
Rleak3 dsrc 0 100Meg
* interrupteur serie
M2 amp g_s ssrc ssrc IPD60
M3 trx g_s ssrc ssrc IPD60
* derivation amortie
Rdamp trx shd 4.7
M4 shd g_h hsrc hsrc IPD60
M5 0 g_h hsrc hsrc IPD60
* charge fictive 50 ohms
M7 amp g_d dsrc dsrc IPD60
M8 dl g_d dsrc dsrc IPD60
Rdum dl 0 50
* TVS bidirectionnelle
Dt1 trx mid DTVS
Dt2 0 mid DTVS
* reseau d'adaptation et transducteur
Lser trx nl {L_SER:.6g} Rser=0.1
Csh nl 0 {C_SHUNT:.6g}
C0 nl 0 {C0:.6g}
Rm nl nm1 {RM:.6g}
Lmot nm1 nm2 {LM:.6g}
Cmot nm2 0 {CM:.6g}
{MODELS}
.options plotwinsize=0
.tran 0 {T_END:.9g} 0 2n
.end
"""


CONFIGS = {
    'actuel': dict(d5=True, cs='330p', ch='330p', cd='1n'),
    'propose': dict(d5=False, cs='1.5n', ch='2.2n', cd='2.2n'),
}
VTH = 3.5


def analyse(name, d, fall):
    t = d['time']
    ug = np.arange(t[0], t[-1], 2e-9)
    g = {k: np.interp(ug, t, v) for k, v in d.items() if k != 'time' and v.shape == t.shape}
    vgs_s = g['v(g_s)'] - g['v(ssrc)']
    vgs_h = g['v(g_h)'] - g['v(hsrc)']
    vgs_d = g['v(g_d)'] - g['v(dsrc)']
    env = g['v(env)']
    on_s, on_h, on_d = vgs_s > VTH, vgs_h > VTH, vgs_d > VTH

    def first(mask, t0, t1):
        idx = np.where(mask & (ug >= t0) & (ug < t1))[0]
        return None if len(idx) == 0 else float(ug[idx[0]])

    def rel(x, t0):
        return None if x is None else round((x - t0) * 1e9)

    def at(x):
        return None if x is None else round(float(np.interp(x, ug, env)) * 100)

    # coupure
    t_d_on = first(on_d, T_B, T_U)
    t_s_off = first(~on_s, T_B, T_U)
    t_h_on = first(on_h, T_B, T_U)
    # reprise
    t_h_off = first(~on_h, T_U, T_END)
    t_s_on = first(on_s, T_U, T_END)
    t_d_off = first(~on_d, T_U, T_END)
    zone_f = (ug >= T_B) & (ug < T_U)
    zone_r = (ug >= T_U) & (ug < T_END)
    # fenetre "circuit ouvert" : ni serie ni charge fictive ne conduisent alors que de l'RF est present
    gap = (~on_s) & (~on_d) & (env > 0.05)
    amp_pk = lambda m: round(float(np.max(np.abs(g['v(amp)'][m]))), 1)
    res = dict(
        cas=name, descente_rf=fall,
        coupure=dict(
            charge_fictive_ferme_ns=rel(t_d_on, T_B), rf_a_cet_instant_pct=at(t_d_on),
            serie_ouvert_ns=rel(t_s_off, T_B), rf_a_cet_instant_pct_serie=at(t_s_off),
            derivation_fermee_ns=rel(t_h_on, T_B),
            rf_zero_ns=round((FALL[fall][1]) * 1e9),
            fenetre_circuit_ouvert_avec_rf_ns=round(float(np.sum(gap & zone_f)) * 2),
            pic_v_ampli_V=amp_pk(zone_f)),
        reprise=dict(
            derivation_ouverte_ns=rel(t_h_off, T_U), serie_ferme_ns=rel(t_s_on, T_U),
            charge_fictive_ouverte_ns=rel(t_d_off, T_U),
            fenetre_circuit_ouvert_avec_rf_ns=round(float(np.sum(gap & zone_r)) * 2),
            chevauchement_serie_derivation_ns=round(float(np.sum(on_s & on_h & zone_r)) * 2),
            pic_v_ampli_V=amp_pk(zone_r)),
        chevauchement_serie_derivation_coupure_ns=round(float(np.sum(on_s & on_h & zone_f)) * 2),
    )
    return res


def main():
    results = []
    for cname, cfg in CONFIGS.items():
        for fall in FALL:
            name = f'{cname}_descente_{fall}'
            p = OUT / f'{name}.cir'
            p.write_text(deck(name, cfg, fall), encoding='utf8')
            r = run_spice(p, timeout=1500)
            if not r['completed']:
                raise RuntimeError(f'{name}: {r}')
            results.append(analyse(name, read_raw(p.with_suffix('.raw')), fall))
            print(name, 'ok', r['seconds'], 's', flush=True)
    (OUT / 'resultats.json').write_text(json.dumps(results, indent=1, ensure_ascii=False), encoding='utf8')
    print(json.dumps(results, indent=1, ensure_ascii=False))


if __name__ == '__main__':
    main()
