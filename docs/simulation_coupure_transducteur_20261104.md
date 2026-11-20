# Simulation de la coupure transducteur — pire cas (4 novembre 2026)

Premier essai LTspice, sans mesure. Script : `tools/sim_coupure_transducteur_20261104.py`. Netlists, fichiers `.raw`, `resultats.json` et la figure `extinction_120W.png` : `simulation/ltspice/coupure_transducteur_20261104/`.

## Scénario

L'ampli émet son maximum (120 W continu, source de Thévenin 50 Ω, tension à vide 219 V crête) et **ni GATE ni SHUTDOWN n'agissent**. À t = 80 µs le net `Blanking` tombe. La coupure ne repose que sur l'interrupteur série (Q2/Q3), la dérivation amortie (R174 + Q4/Q5), leurs délais RC + diode et les pilotes isolés (retard 75 ns).

## Modèles et hypothèses (non mesurés)

- **Transducteur** : modèle de Butterworth-Van Dyke à 500 kHz, C0 = 2 nF, Cm = 0,4 nF, Lm = 253 µH, Rm = 99,5 Ω (Qm = 8), rendement acoustique supposé 100 %. La pression est prise proportionnelle au courant de la branche motionnelle. Ce ne sont pas les valeurs d'un transducteur réel (CTX-500 ou autre).
- **Réseau d'adaptation** : en L (série 15,8 µH, shunt 1,18 nF), calculé pour 50 Ω à 500 kHz. Le réseau réel du projet n'est pas défini.
- **MOSFET** : modèle VDMOS générique calé sur les valeurs DigiKey de l'IPD60R360P7 (Rds(on) environ 0,3 Ω, Ciss 555 pF) et un Coss estimé (environ 22 pF à 400 V). Ce n'est pas le modèle SPICE du fabricant.
- **Ampli** : source idéale. La simulation **ne peut pas dire s'il survit**, seulement quelles contraintes il subit.
- **Non simulé** : le délai de détection avant `Blanking` (comparateurs, U74, U58, U75B). Le firmware de moyenne de puissance n'est pas simulé non plus.

## Résultats (ampli à 120 W, blanking en régime permanent)

| Grandeur | Résultat |
|---|---|
| Puissance dans le transducteur avant blanking | 118 W |
| Ouverture de l'interrupteur série après `Blanking` | 90 ns |
| Fermeture de la dérivation | 310 ns (aucun chevauchement des deux, 0 ns) |
| Pression acoustique à −20 dB (10 %) | 12,5 µs (Qm = 8) |
| Pression acoustique à −40 dB (1 %) | 24 µs |
| Énergie après le blanking, en temps équivalent à pleine puissance | 2,0 à 2,5 µs (selon la phase du défaut) |
| Pic Vds des MOSFET série (pire phase, 90° et 270°) | **417 V** (marge 1,4× sur 600 V) |
| Pic de courant : série / dérivation | 2,2 A / 3,5 A (limite 9 A) |
| Tension à la sortie de l'ampli après ouverture | 219 V crête (tension à vide) |
| Tension sur la ligne après l'interrupteur / à la borne du transducteur | 214 V / 209 V |
| Énergie dans R174 | 0,07 mJ |
| Résiduel d'émission après la coupure (60 à 83 µs) | **−57 dB** en pression (2·10⁻⁶ en intensité) |

Sans la dérivation : résiduel −38 dB (1,7·10⁻⁴ en intensité) et pic à la borne du transducteur 247 V (contre 209 V).

Sensibilité au facteur de qualité mécanique du transducteur (le ring-down est surtout acoustique) :

| Qm | −20 dB | −40 dB | Temps équivalent |
|---|---|---|---|
| 4 | 7,5 µs | 15 µs | 1,3 µs |
| 8 | 12,5 µs | 24 µs | 2,2 µs |
| 16 | 20 µs | 42 µs | 3,6 µs |
| 30 | 31,5 µs | 63 µs | 5,4 µs |

## Lecture par rapport aux limites FDA (Track 3, non ophtalmique : ISPTA.3 ≤ 720 mW/cm², ISPPA.3 ≤ 190 W/cm², MI ≤ 1,9)

Hypothèse de lecture (à valider) : le budget d'ISPTA d'une exposition isolée est 720 mW/cm² × 1 s = 720 mJ/cm². L'intensité de pic réelle du transducteur n'est pas connue ; je l'évalue à l'ISPPA maximal autorisé, 190 W/cm².

- **Segment « blanking → RF coupé »** : 190 W/cm² × 2,5 µs = 0,5 mJ/cm², soit **0,07 % du budget** (0,15 % avec Qm = 30). Cette partie n'est pas limitante.
- **Résiduel après coupure** : 190 W/cm² × 2·10⁻⁶ = 0,4 mW/cm², soit **0,05 %** de la limite. Sans la dérivation : environ 32 mW/cm², soit 4,5 %. La dérivation n'est pas indispensable pour la limite, mais elle améliore beaucoup ce résiduel.
- **MI et ISPPA** : la coupure ne les réduit pas. Ce sont des pics, atteints en moins de deux cycles si l'ampli émet 120 W. Ils dépendent du réglage de tension et de la sensibilité du transducteur, pas de l'interrupteur.
- **Ce qui est limitant** : à 190 W/cm² continu, le budget d'ISPTA est atteint en 3,8 ms (14 ms à 50 W/cm²). La **détection** décide donc, pas l'interrupteur : le comparateur rapide ne voit pas un ampli à 120 W qui reste sous son seuil, seule la moyenne de puissance du firmware agit, avec sa latence. Elle n'est pas simulée ici.

## Constats importants

1. **Le MOSFET série subit 417 V** au pire instant (ouverture au passage par le pic de courant : 219 V côté ampli plus environ 200 V de coup d'inductance côté transducteur). La marge est de 1,44× sur 600 V, juste sous la règle des 70 %. Un FCD360N65S3R0 (650 V) donnerait 1,56×. Je recommande de passer à ce MOSFET, ou d'ajouter un écrêteur par MOSFET, avant le PCB.
2. **La dérivation ne raccourcit pas le ring-down acoustique** (temps équivalent 2,2 µs avec, 2,0 µs sans). Il est fixé par le Q mécanique du transducteur. Son utilité réelle est de réduire le résiduel de −38 à −57 dB et le pic de tension à la borne de 247 à 209 V.
3. **MOSFET série en court-circuit (défaut non couvert)** : la dérivation se ferme alors sur l'ampli à travers 4,7 Ω. Courant de dérivation 4,3 A crête, soit environ 40 W dans R174 (2 W) : elle brûle. Le transducteur reçoit encore −15 dB en pression (**2,9 % de la puissance**), soit environ 5,6 W/cm² avec un ISPPA de 190 W/cm² : le budget d'ISPTA de 720 mJ/cm² serait atteint en 0,13 s. La détection par la grille ne voit pas ce défaut, et **le relais de secours a été retiré** (décision du 4 novembre 2026, coût) : ce cas n'est donc plus couvert. Un relais de puissance ordinaire, pour environ 1 à 2 USD, le couvrirait.
4. **Survie de l'ampli** : non démontrable. Il voit un circuit ouvert (tension à vide 219 V). La fiche Tomco ne donne pas sa tenue en charge ouverte. Ce qui est documenté, c'est la protection auto-réinitialisable contre les transitoires réfléchis.

## À faire ensuite

Valider le modèle sur banc (impédance réelle du transducteur et du réseau, MOSFET réel, pic de tension à l'ouverture), simuler le délai de détection complet avec le firmware de moyenne, et choisir la tension de blocage du MOSFET série (650 V recommandé).
