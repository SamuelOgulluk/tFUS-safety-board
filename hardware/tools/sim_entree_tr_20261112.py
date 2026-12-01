"""Simulation LTspice de l'entree TR : source TTL 50 ohms -> R190 -> LED TLP291 (D13 antiparallele) -> phototransistor + R191 (2,2 k)
-> 74LVC1G14 (Schmitt) -> PB6. Modeles comportementaux (pas de modele fabricant disponible) :
  LED : Vf d'environ 1,18 V a 8 mA, tension inverse max 5 V ; phototransistor : Ic = CTR x If filtre (constante de temps montee/descente),
  sature a 0,2 V ; Schmitt 74LVC1G14 a 3,3 V : VT+ 1,5 V / VT- 1,1 V (hypothese milieu de la plage du datasheet), 2 ns, sortie 50 ohms + 7 pF (broche PB6).
Hypotheses a verifier au banc : CTR reel, constantes de temps de l'optocoupleur (typ. 3 us a RL = 100 ohms, plus lent avec 2,2 k).
Usage : python hardware/tools/sim_entree_tr_20261112.py
"""
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from spice_raw import read as read_raw
from run_ltspice_20261103 import run as run_spice, ROOT

OUT = ROOT / 'hardware/simulation/ltspice/entree_tr_20261112'
OUT.mkdir(parents=True, exist_ok=True)
VIH_MCU = 2.31      # 0,7 x 3,3 V (conservateur)
T0 = 20e-6


def deck(name, hi, lo, width, ctr, ton, toff):
    pw = (f'PWL(0 {lo} {T0:.9g} {lo} {T0 + 20e-9:.9g} {hi} {T0 + width:.9g} {hi} {T0 + width + 20e-9:.9g} {lo})')
    tend = T0 + width + 150e-6
    return f"""* {name}
Vtr tr_src mgnd {pw}
Rs tr_src mri_sig 50
R190 mri_sig a 470
Vled a ad 0
Dled ad mgnd DLED
D13 mgnd ad D4148
Rleak mgnd 0 1G
* phototransistor : courant LED filtre (ton montee, toff descente), Ic = CTR x If
Bx x 0 V=I(Vled)
Cf f 0 1n
Bf 0 f I=1n*(V(x)-V(f))/(V(x)>V(f)?{ton:.6g}:{toff:.6g})
Rf f 0 1G
V33 vdd 0 3.3
R191 vdd c 2.2k
Cc c 0 10p
Bc c 0 I=min({ctr}*V(f),max(V(c)-0.2,0)/10)
* 74LVC1G14 : inverseur a hysteresis, puis broche PB6
Bs y 0 V=if(V(c)>1.5,0,if(V(c)<1.1,3.3,V(yd)))
Ryd y yd 100
Cyd yd 0 20p
Rout y tr_in 50
Cpin tr_in 0 7p
.model DLED D(Is=1e-12 N=2 Rs=5 Bv=5 Ibv=1u Cjo=30p)
.model D4148 D(Is=2.5n N=1.75 Rs=0.6 Cjo=2p Bv=75 Ibv=1u)
.options plotwinsize=0
.tran 0 {tend:.9g} 0 10n
.end
"""


def cross(t, v, level, rising, t_from):
    m = (t >= t_from)
    t, v = t[m], v[m]
    s = (v[:-1] < level) & (v[1:] >= level) if rising else (v[:-1] > level) & (v[1:] <= level)
    idx = np.where(s)[0]
    if len(idx) == 0:
        return None
    i = idx[0]
    return float(t[i] + (level - v[i]) / (v[i + 1] - v[i]) * (t[i + 1] - t[i]))


CASES = [
    # nom, niveau haut, niveau bas, largeur, CTR, ton, toff
    ('nominal_5V_100us', 5.0, 0.0, 100e-6, 3.0, 2e-6, 8e-6),
    ('pire_2V4_ctr0.7_100us', 2.4, 0.4, 100e-6, 0.7, 4e-6, 15e-6),
    ('pire_2V4_ctr0.7_10us', 2.4, 0.4, 10e-6, 0.7, 4e-6, 15e-6),
    ('pire_2V4_ctr0.7_5us', 2.4, 0.4, 5e-6, 0.7, 4e-6, 15e-6),
    ('nominal_5V_5us', 5.0, 0.0, 5e-6, 3.0, 2e-6, 8e-6),
    ('nominal_5V_2us', 5.0, 0.0, 2e-6, 3.0, 2e-6, 8e-6),
    ('max_5V5_ctr6_100us', 5.5, 0.0, 100e-6, 6.0, 1.5e-6, 6e-6),
    ('bas_0V8_haut_5V_100us', 5.0, 0.8, 100e-6, 3.0, 2e-6, 8e-6),
    ('negatif_-5V_haut_5V_100us', 5.0, -5.0, 100e-6, 3.0, 2e-6, 8e-6),
]


def analyse(name, d, hi, lo, width):
    t = d['time']
    src = d['v(tr_src)']
    tin = d['v(tr_in)']
    c = d['v(c)']
    iled = d['i(vled)']
    vrev = -min(float(np.min(d['v(ad)'] - d['v(mgnd)'])), 0.0)
    t_in = cross(t, src, 2.5 if hi > 2.5 else hi / 2, True, T0 - 1e-6)
    t_up = cross(t, tin, VIH_MCU, True, T0 - 1e-6)
    t_dn = cross(t, tin, VIH_MCU, False, (t_up or T0))
    res = dict(cas=name, source=f'{lo} -> {hi} V, largeur {width * 1e6:g} us',
               courant_LED_mA=round(float(np.max(iled)) * 1e3, 2),
               courant_LED_bas_uA=round(float(np.interp(T0 - 2e-6, t, iled)) * 1e6, 2),
               tension_inverse_LED_V=round(vrev, 2),
               collecteur_min_V=round(float(np.min(c)), 2),
               TR_IN_max_V=round(float(np.max(tin)), 2),
               TR_IN_min_V=round(float(np.min(tin)), 3))
    if t_up is not None and t_in is not None:
        res['retard_front_montant_us'] = round((t_up - t_in) * 1e6, 2)
        if t_dn is not None:
            res['largeur_TR_IN_us'] = round((t_dn - t_up) * 1e6, 2)
            res['retard_front_descendant_us'] = round((t_dn - (t_in + width)) * 1e6, 2)
            res['passe_le_filtre_3u2'] = bool((t_dn - t_up) >= 3.2e-6)
    else:
        res['TR_IN_detecte'] = False
    return res


def main():
    results = []
    for name, hi, lo, width, ctr, ton, toff in CASES:
        p = OUT / f'{name}.cir'
        p.write_text(deck(name, hi, lo, width, ctr, ton, toff), encoding='utf8')
        r = run_spice(p, timeout=300)
        if not r['completed']:
            raise RuntimeError(f'{name}: {r}')
        results.append(analyse(name, read_raw(p.with_suffix('.raw')), hi, lo, width))
        print(name, 'ok', r['seconds'], 's', flush=True)
    (OUT / 'resultats.json').write_text(json.dumps(results, indent=1, ensure_ascii=False), encoding='utf8')
    for r in results:
        print(json.dumps(r, ensure_ascii=False))


if __name__ == '__main__':
    main()
