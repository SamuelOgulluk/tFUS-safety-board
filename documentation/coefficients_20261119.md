# Coefficients et grandeurs importantes — 19 novembre 2026

Une seule page pour tout ce qui relie la tension sur le transducteur, la puissance RF et les limites de sécurité. Statuts : **OK** = vient du schéma ou d'une règle fixe ; **LIT.** = valeur de la littérature ou du constructeur, non mesurée ; **PLACEHOLDER** = valeur d'exemple, ne pas utiliser ; **À MESURER** = manque.

Où vivent ces valeurs aujourd'hui (elles ne sont pas dans un seul fichier) :
- GUI : `software/GUI_tfus/safety/fda_limits.json` et `software/GUI_tfus/safety/transducers.json`, calcul dans `software/GUI_tfus/python/safety.py`. Unités : **volts crête** et **kPa/V**.
- Firmware : `circuit_safety/firmware/stm32f401/profiles/*.json` (profil compilé par `hardware/tools/calibration_profile.py`). Unités : **watts**, **mV/√W**, **MPa²/W**.
- Rien ne relie les deux : il n'y a pas de conversion tension ↔ puissance enregistrée (voir « Manques »).

## 1. Chaîne de conversion

transducteur (kPa/V) → pression au foyer → MI, Isppa, Ispta → puissance électrique maximale → seuils de la carte (rapide : volts crête ; lent : mV de l'ADL5511)

- Pression crête au foyer : p = k × V crête (k en kPa/V).
- MI = p (MPa) / √f (MHz) ; Isppa = p² / (2 ρ c) ; Ispta = Isppa × rapport cyclique.
- Puissance électrique crête, si l'entrée est 50 Ω résistifs : P = V² / (2 × 50).

## 2. Limites réglementaires (GUI, `fda_limits.json`) — statut OK

| Grandeur | Limite | Source dans le fichier |
|---|---|---|
| MI | 1,9 | FDA 2023, Track 3 non ophtalmique |
| Isppa | 190 W/cm² | idem |
| Ispta | 720 mW/cm² (0,72 W/cm² dans le profil firmware) | idem |
| Milieu | eau, ρ = 998 kg/m³, c = 1482 m/s | |
| Atténuation | 0,3 dB/cm/MHz × profondeur saisie (0 par défaut) | |
| Marge circuit | 0 % | |

Les trois plafonds s'appliquent ensemble (plus strict que la règle FDA).

## 3. Transducteurs (GUI, `transducers.json`)

| | BrainSonix 30 mm | H-104MR-08 |
|---|---|---|
| f0 | 0,65 MHz | 0,5 MHz |
| k (pression par volt crête) | 100 kPa/V — **LIT.**, extrapolé d'un modèle 55 mm | 65 kPa/V — **LIT.** |
| Mesuré par nous | non | non |
| Foyer / ouverture | 30 mm / 48 mm | 63,2 mm / 64 mm |

Valeurs dérivées (mon calcul, à 50 Ω résistifs, eau libre, sans atténuation) :

| | BrainSonix 30 mm | H-104MR-08 |
|---|---|---|
| p² par watt (MPa²/W) | 1,00 | 0,42 |
| Isppa par watt (W/cm²/W) | 33,8 | 14,3 |
| Puissance crête max (MI = 1,9) | 15,3 V → **2,35 W** | 20,7 V → **4,27 W** |
| Puissance crête max (Isppa = 190) | 23,7 V → 5,6 W | 36,5 V → 13,3 W |
| À 10 W : MI / Isppa | 3,9 / 338 W/cm² | 2,9 / 143 W/cm² |

Dans l'eau libre, c'est le MI qui limite. Vers 10 W, les deux dépassent la limite FDA (sans atténuation de tissu). L'atténuation saisie dans la GUI la réduit.

## 4. Profil firmware (`bench_example.json`)

| Coefficient | Valeur | Rôle | Statut |
|---|---|---|---|
| `id`, `calibration_id` | 1396789809, SYNTHETIC-BENCH-ONLY | identité du profil | PLACEHOLDER |
| `qualified` et 6 qualifications | false | le firmware de production rejette le profil | OK (garde) |
| `frequency_hz` | 517 000 | fréquence exigée à la configuration | PLACEHOLDER (≠ 500 / 650 kHz) |
| `bias_v` | 1,25 V | biais du signal rapide | OK |
| `hi_offset_v`, `lo_offset_v` | 1,2826 / 0,0758 V | seuils à DAC = 0 | OK |
| `threshold_slope` | 0,4566 | volts de seuil par volt de DAC | OK |
| `dac_fs_v` | 2,5 V | pleine échelle du DAC | OK |
| `adc_ref_mv` | 3000 mV | référence MCP3208 | OK |
| `readback_tolerance_mv` | 10 mV | écart toléré entre seuil écrit et relu | OK |
| `fast_min_v_sqrtw` | 0,080 (haute) / 0,805 (sensible) V/√W | amplitude au comparateur par √W | OK (calcul : 0,1·√P × gain) |
| `fast_error_v` | 0,015 V | erreur retranchée du seuil | PLACEHOLDER |
| `rms_a_mv_sqrtw` | 89,57 mV/√W | pente de l'ADL5511 | PLACEHOLDER (mesure) |
| `rms_b_mv` | 15,33 mV | offset de l'ADL5511 | PLACEHOLDER (mesure) |
| `rms_error_mv` | 3 mV | erreur RMS | PLACEHOLDER |
| `rms_power_guard`, `time_guard` | 1,1 | marges sur puissance et durée | choix de conception |
| `rms_floor_w` | 0,001 W | plancher de détection | choix de conception |
| `maximum_power_w` | 100 W | plafond absolu | OK (Tomco) |
| `pressure_squared_mpa2_per_w` | 0,05 | puissance max selon MI | **PLACEHOLDER, faux** |
| `intensity_wcm2_per_w` | 10 | puissance max selon Isppa / Ispta | **PLACEHOLDER, faux** |
| `mi_limit`, `isppa_limit`, `ispta_limit` | 1,9 / 190 / 0,72 | plafonds du profil | OK |
| `response_guard_us` | 20 000 µs | énergie réservée avant arrêt RF | à valider au banc |

Configuration d'un tir (`bench_shot_example.json`) : `forward_peak_w`, `reflected_peak_w`, `short_average_w` + `short_window_ms` (100 ms), `long_average_w` (fenêtre 10 s), `mi_max`, `isppa_max`, `ispta_max`, `host_timeout_ms` (50 à 250 ms).

## 5. Gammes et seuils rapides (schéma)

| | Gamme haute | Gamme sensible |
|---|---|---|
| Gain total | 0,8006 | 8,064 |
| Plage indicative | 1–100 W | 0,01–1 W |

- Amplitude au prélèvement : 0,1·√P volts crête (coupleur −40 dB, 50 Ω).
- Seuils DAC : VHI = 1,2826 + 0,4566 × VDAC ; VLO = 0,0758 + 0,4566 × VDAC (plage 1,28–2,42 V et 0,08–1,22 V).
- Choix de gamme par le firmware : gamme sensible tentée en premier si la limite est ≤ 1 W, sinon gamme haute ; repli sur l'autre si le DAC ne peut pas atteindre le seuil.
- Seuil calculé : a = `fast_min_v_sqrtw` × √limite − `fast_error_v`, arrondi vers l'arrêt le plus tôt.

Conséquence avec `fast_error_v` = 15 mV (gamme haute) : à 2,35 W le seuil est retranché de 12 % en amplitude, la coupure se fait vers **77 %** de la puissance visée ; à 4,3 W vers 83 % ; à 10 W vers 88 %.

## 6. Manques et incohérences à régler

1. **Placeholders du firmware ≠ transducteurs de la GUI.** Pour BrainSonix, le calcul donne 1,00 MPa²/W et 33,8 W/cm²/W contre 0,05 et 10 dans le profil : le firmware autoriserait environ 20 fois plus de puissance pour le MI. Le profil est rejeté en production, mais il faut le remplacer par un profil dérivé du transducteur utilisé.
2. **Impédance d'entrée du transducteur (module et phase à f0, avec son réseau d'accord)** : enregistrée nulle part. Sans elle, on ne peut pas passer des volts de la GUI aux watts du firmware. Hypothèse prise ici : 50 Ω résistifs.
3. **k mesuré à l'hydrophone** pour les deux transducteurs (aujourd'hui `measured: false`).
4. **Fréquence** : le profil dit 517 kHz, les transducteurs 500 et 650 kHz ; le firmware refuse un tir si la fréquence diffère.
5. **Étalonnage électrique** (`rms_a`, `rms_b`, erreurs, gain réel des deux voies rapides) : le fichier de mesures `output/corrections_20261113/calibration_measurements.csv` ne contient que l'en-tête.
6. **Couplage et directivité** du coupleur réel (−40 dB nominal) et sens de câblage J1 / J2.
7. **Délai réel d'arrêt RF** pour `response_guard_us`.

Fait le 19 novembre : `firmware/stm32f401/tools/profile_from_transducer.py` génère le profil firmware d'un transducteur depuis `transducers.json` (f0, k, limites FDA ; impédance passée par `--z-in-ohm`, 50 Ω par défaut). Profils produits, tous non qualifiés : `profiles/brainsonix_30_mm_unqualified.json` (1,00 MPa²/W, 33,81 W/cm²/W, 650 kHz) et `profiles/h_104mr_08_unqualified.json` (0,4225 MPa²/W, 14,28 W/cm²/W, 500 kHz). Les autres coefficients (carte, détecteurs, DAC) sont recopiés de `bench_example.json` et gardent son statut. Avec les formules du firmware : puissance crête max 2,35 W (MI) pour BrainSonix et 4,27 W pour le H-104MR ; **puissance moyenne max 21 mW et 50 mW** à cause de l'Ispta de 0,72 W/cm² en eau libre, ce qui bloquerait un protocole tFUS à rapport cyclique usuel tant que les limites ne sont pas dérivées (atténuation) ou remplacées par celles du protocole.
