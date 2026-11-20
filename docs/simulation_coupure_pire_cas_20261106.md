# Étage de coupure transducteur : étude de pire cas avant fabrication (2026-11-06)

Script : `tools/sim_coupure_pire_cas_20261106.py` (étapes `load`, `timing`, `enable`, `supply`, à lancer **une par une**). Résultats : `simulation/ltspice/coupure_pire_cas_20261106/resultats_*.json`.
Base : modèle du 4 novembre (`docs/simulation_coupure_transducteur_20261104.md`) : ampli 120 W (Thévenin 50 Ω, 219 V crête à vide), 2 × IPA60R360P7 en série, dérivation R174 (4,7 Ω) + 2 × IPA60R360P7, TVS D4, commandes **idéalisées** (RC + diode, retard pilote 75 ns), transducteur et réseau **fictifs**, MOSFET **générique** (pas le modèle du fabricant).
Ce que ça ne couvre pas : le PCB réel (inductances de grille), le comportement de l'ampli Tomco, la thermique, le vrai transducteur.

## 1. Charge inconnue / fréquence (coupure à 120 W, deux phases)
| Cas | Pic Vds série | Pic tension à la borne | Courant TVS | Énergie TVS |
|---|---|---|---|---|
| nominal | 417 V | 209 V | 1,7 A | 0,018 mJ |
| C0 = 1 nF | 411 V | 207 V | 1,4 A | 0,013 mJ |
| **C0 = 4 nF** | **428 V** | 174 V | 2,4 A | 0,036 mJ |
| L réseau ×0,7 / ×1,3 | 412 / 419 V | 152 / **251 V** | 1,4 / 1,9 A | 0,013 / 0,026 mJ |
| transducteur débranché | 219 V | — | 0,45 A | 0,010 mJ |
| sortie en court-circuit | 219 V | 0 | 0 | 0 |
| 250 kHz / 1 MHz / 2 MHz | 383 / **422** / 330 V | 239 / 166 / 46 V | 0,7 / 1,1 / 0,5 A | ≤ 0,022 mJ |

- Le pic Vds du MOSFET série reste entre **411 et 428 V** pour toutes les charges testées : 1,40× à 1,46× de marge sur 600 V (règle 70 % = 420 V : **dépassée de 8 V au pire cas**). Avec un MOSFET 650 V : 428/650 = 0,66.
- La TVS D4 (1,5KE200CA) absorbe au plus 0,036 mJ par coupure, loin de ses 1,5 kW / 10 ms : pas de problème d'énergie. Elle conduit pourtant dès 189 V, donc à chaque coupure à pleine puissance : prévoir une TVS qui supporte des milliers de coupures (c'est le cas pour de telles énergies).
- R174 : ≤ 0,09 mJ par coupure (sauf défaut du MOSFET série, voir l'étude du 4 novembre).

## 2. Court-circuit série/dérivation et tolérances des délais
Variations : R et C des délais ±10 %, retards pilote 50 à 120 ns, seuils 1,4 à 1,9 V, deux phases.
- **Coupure** : aucun chevauchement (0 ns) dans les 5 coins. Ouverture série 64 à 136 ns, fermeture dérivation 244 à 404 ns : la dérivation ferme **au moins 150 ns après** l'ouverture série.
- **Remise en service (blanking qui remonte)** : aucun chevauchement. La dérivation s'ouvre en 68 à 138 ns, la série se ferme en 238 à 400 ns : la série ferme **au moins 100 ns après** l'ouverture de la dérivation.
- Limite : ce sont les délais du modèle idéalisé. Les vrais seuils et délais des portes (U92, U95, U96, U27…), des pilotes STGAP et la température ne sont pas dans le modèle. À mesurer au banc : VGS série et VGS dérivation sur le même écran.

## 3. Surtension à la remise en service (nouveau)
À la remontée du blanking avec l'ampli déjà à 120 W, la tension à la borne du transducteur monte à **263–270 V** crête (2,6× la tension nominale de 100 V), plus que lors de la coupure (209 V). La ligne côté interrupteur reste à 150–190 V (la TVS écrête). **À comparer à la tension maximale admissible du transducteur** (inconnue). Normalement l'ampli ne doit pas émettre quand on remet la voie en service (GATE bas) : ce cas n'est un risque que si la remise en service se fait pendant l'émission.

## 4. Perte d'alimentation (120 W en émission)
- Perte du 3,3 V logique : coupure normale (série s'ouvre en 90 ns, Vds 417 V).
- Perte des 15 V isolés, pilotes qui tirent la grille à 0 : série s'ouvre en 10 ns, **Vds 432 V** (pas de dérivation).
- Perte des 15 V avec **sorties de pilote en haute impédance** : seules les résistances de 100 kΩ déchargent les grilles : Vgs encore **8,3 V après 83 µs** (τ ≈ 130 µs, passage sous 3 V vers 200 µs). La voie **reste passante quelques centaines de µs** et la dérivation ne ferme pas. Énergie : ≈ 120 W × 0,2 ms ≈ 24 mJ. À confirmer avec le comportement réel du STGAP2S (UVLO) à la perte de l'alimentation.

## Constats et propositions (aucune modification faite)
1. **Passer Q2/Q3 (et Q4/Q5) en 650 V** (même boîtier TO-220F isolé, même brochage à vérifier) : marge 1,52× sur 428 V (contre 1,40× aujourd'hui) et règle des 70 % respectée (428/650 = 0,66). La recommandation du 4 novembre n'a pas été appliquée (la carte a toujours l'IPA60R360P7). C'est le point matériel le plus net.
2. Confirmer la tension maximale du transducteur (≥ 270 V) ou garantir que le blanking ne remonte jamais pendant l'émission.
3. Mesurer au banc : recouvrement VGS série/dérivation (coupure et remise en service), comportement des pilotes à la perte de l'alimentation.
4. Défaut MOSFET série en court-circuit, absence de relais de secours, contrôle de passage réel de la voie : voir `docs/simulation_coupure_transducteur_20261104.md` (point 3) et `docs/anticipation_problemes_20261106.md` (points 2 et 3) : inchangés.
