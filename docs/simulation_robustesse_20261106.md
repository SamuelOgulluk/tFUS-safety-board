# Simulation de robustesse de la chaîne de protection RF rapide (2026-11-06)

Script : `tools/sim_robustesse_20261106.py`. Résultats bruts : `simulation/ltspice/robustesse_20261106/resultats_*.json`.
Modèles : LTspice, OPA810 (TI) et TLV3501 (TI, remplaçant du TLV3502). Profil de seuils = profil firmware **non qualifié** (exemple de banc). Le PCB n'est pas simulé (pistes, plans de masse, couplages absents).
Limites : glitchs testés à x = 0,90 du seuil seulement (pas 0,80) ; entrées AC-couplées idéales ; hypothèses de tolérance (DAC 1,5 mV, offsets comparateurs ±5 mV, OPA810 ±3 mV) non issues de mesures.

## 1. Régime établi (CW), seuil = fast_min·√P − 15 mV
| Gamme / limite | Pas de déclenchement jusqu'à | Marge à 90 % de la consigne | Premier déclenchement |
|---|---|---|---|
| 100 W (g0) | 98 % | 67 mV | 100 % |
| 1 W (g1) | 98 % | 69 mV | 100 % |
| 10 W (g0) | 90 % | 11 mV | **95 %** (côté bas) |
| 0,1 W (g1) | 90 % | 11 mV | **95 %** |

Le décalage fixe de 15 mV pèse de plus en plus sur les petites limites : à 10 W et 0,1 W la chaîne déclenche dès ~95 % de la consigne, donc un fonctionnement à plus de 90 % de la limite risque un déclenchement intempestif.

## 2. Bruit propre
Bruit RMS sur RF_CMP (10 Hz – 100 MHz) : **82 µV** (g0), **268 µV** (g1). Très inférieur aux marges (≥ 3 mV à 98 %, 11 mV à 90 % sur 10 W) : le bruit thermique/propre n'est pas un problème.

## 3. Dépassement au démarrage (pic de puissance)
Dépassement d'enveloppe minimal qui déclenche, pour un point de fonctionnement à x de la consigne (statique = 1/x − 1) :
- x = 0,90 : ≈ 12 % (statique 11 %) ; 15–40 % pour un pic de 1–3 µs selon la phase.
- x = 0,95 : ≈ 8 % (statique 5,3 %) ; 25 % pour un pic de 1 µs en quadrature.

Conclusion : la chaîne ne déclenche pas plus tôt que le seuil statique sur un dépassement lent (≥ 3 µs) ; les pics très courts (1 µs) sont même un peu atténués. Un dépassement de démarrage de quelques % **ne** provoque pas de coupure tant que le point de fonctionnement reste ≤ ~90 % de la consigne ; au-delà (95 %) un dépassement de 8 % suffit.

## 4. Impulsions parasites (x = 0,90)
Amplitude minimale qui déclenche :
| Point d'injection | 2 ns | 20 ns | 200 ns |
|---|---|---|---|
| RF_CMP (après tampon) | 1 V | **0,1 V** | 0,1 V |
| Entrée RF | 1 V | 0,3 V | 0,3 V |
| Seuil haut (DAC) | pas de déclenchement ≤ 2 V | idem | 3 V |
| Alim 5 V (impulsion négative) | aucun ≤ 2 V | aucun | aucun |
| Référence 2,5 V (impulsion négative) | aucun ≤ 2 V | aucun | aucun |
Une impulsion de 100 mV de ≥ 20 ns sur RF_CMP suffit à déclencher quand on est à 90 % : cohérent avec la marge de 67 mV. Une pointe de commutation couplée sur ce nœud (voisinage du 5 V / de la logique) est le risque principal d'intempestif. L'alim 5 V et la référence 2,5 V sont bien rejetées dans les amplitudes testées.

## 5. Tolérances (Monte-Carlo analytique, 20 000 tirages)
Puissance de déclenchement / consigne (médiane ; plage 0,1 %–99,9 %) :
| Résistances | 100 W | 10 W | 1 W | 0,1 W |
|---|---|---|---|---|
| 1 % | 0,95 (0,92–0,98) | 0,85 (0,72–0,95) | 0,95 (0,90–**1,00**) | 0,85 (0,72–0,96) |
| 0,1 % | 0,96 (0,94–0,98) | 0,87 (0,81–0,92) | 0,96 (0,94–0,98) | 0,87 (0,81–0,92) |
**Correction (même jour)** : dans le schéma actuel (`detection_rapide`), R11, R12, R13, R14, R15, R16, R109–R112, R154 et R155 sont **déjà à 0,1 %**. Les lignes « 1 % » ci-dessus sont donc une hypothèse comparative, pas l'état de la carte ; la ligne « 0,1 % » est la bonne : pire cas ≈ 0,80–0,81 de la consigne sur 10 W et 0,1 W, 0,93–0,98 sur 100 W et 1 W. L'écart de ~13 % sur les petites limites vient surtout de la marge fixe `fast_error` = 15 mV du profil firmware (valeur d'exemple non qualifiée) : à régler par l'étalonnage du profil, pas par un changement de composants.

## 6. Mise sous tension (rampe 5 V 0,2 / 1 / 5 ms, DAC à 0 V ou 1,25 V)
Aucune de ces simulations n'est armée. Pendant la rampe la sortie basse (fenêtre) monte jusqu'à ~5 V dans tous les cas, la sortie haute jusqu'à 2,5 V quand le DAC est à 0 V ; l'état final est à 0 V (aucun maintien). Avec la rampe de 0,2 ms et dans un cas à 1 ms, le critère « déclenche après la rampe » est vrai, signe que les comparateurs basculent encore juste après la fin de la rampe.
**Conséquence** : le verrou asynchrone peut mémoriser un faux déclenchement au démarrage. Il faut s'assurer que le verrou est **effacé après stabilité des alimentations** (CLEAR_N / PWR5_OK, repos initial du firmware) et que le DAC est à une valeur sûre avant le premier armement. À confirmer au banc sur la carte réelle ; non démontré par cette simulation seule.

## Ce que cela dit et ne dit pas
- Pas de déclenchement intempestif en régime établi tant qu'on reste ≤ ~90 % de la consigne (≤ 95 % sur 100 W / 1 W).
- Les risques identifiés : (a) petites limites à 10 W / 0,1 W (marge fixe de 15 mV du profil, résistances déjà à 0,1 %) ; (b) pointes de 100 mV / 20 ns sur RF_CMP ; (c) démarrage et état du verrou.
- Non couvert : couplages réels du PCB, plans de masse ajoutés, comportement thermique, vraies tolérances composants, glitchs à x = 0,80.
