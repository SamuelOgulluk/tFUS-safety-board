# Simulation LTspice de l'entrée TR (12 novembre 2026)

Script : `tools/sim_entree_tr_20261112.py`, résultats : `simulation/ltspice/entree_tr_20261112/resultats.json`.
Chaîne simulée : source TTL 50 Ω → R190 470 Ω → LED du TLP291 (D13 en antiparallèle) → phototransistor + R191 2,2 kΩ à 3,3 V → 74LVC1G14 → PB6 (50 Ω + 7 pF).

**Modèles comportementaux, pas de modèle fabricant** : LED (Vf environ 1,18 V à 8 mA, inverse max 5 V), phototransistor (Ic = CTR × courant LED filtré, constantes de temps montée/descente), Schmitt VT+ 1,5 V / VT- 1,1 V. Le CTR (0,7 à 6) et les constantes de temps sont des hypothèses, à mesurer au banc. Les dépassements (-0,25 V / 3,55 V) vus avec l'intégration trapèze disparaissent avec la méthode Gear : artefact numérique.

| Cas | Courant LED | Retard du front montant TR_IN | Résultat |
|---|---|---|---|
| 5 V, CTR 3, 100 µs | 7,3 mA | 0,12 µs | lu |
| pire cas : haut 2,4 V, CTR 0,7 | 2,7 mA | 3,5 µs | lu (largeurs 100, 10 et 5 µs) |
| 5,5 V, CTR 6 | 8,2 mA | 0,05 µs | lu |
| bas 0,8 V | 5 µA à l'état bas | n/a | pas de faux front |
| -5 V à l'état bas | LED en inverse 0,68 V (D13) | 1,6 µs | lu, LED protégée |
| 5 V, impulsions de 5 et 2 µs | 7,3 mA | 0,12 µs | `TR_IN` plus large que l'entrée (30 et 24 µs) |

Le front descendant de `TR_IN` est retardé de 5 à 26 µs (blocage du phototransistor) : sans conséquence, le firmware n'utilise que le front montant. Une impulsion TR de moins de 4 µs environ serait rejetée par le filtre d'entrée de 3,2 µs du timer si elle n'était pas élargie par l'optocoupleur ; le modèle ne permet pas de l'affirmer.
