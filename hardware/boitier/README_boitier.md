# Boîtier de la carte RF Safety (PLA)

Conception non imprimée et non essayée. Les cotes viennent du PCB actuel (`hardware/board_safety`) et des modèles 3D KiCad. Les points à confirmer avant d'imprimer sont en fin de document.

![plan](apercus/plan_boitier.png)

## Vue d'ensemble

| | |
|---|---|
| Dimensions | environ 315 × 156 mm, 64 mm de haut sans les boutons |
| Construction | deux demi-boîtiers (base et couvercle coupés en x = 145 mm), chaque pièce tient sur un plateau de 220 × 220 mm |
| Épaisseurs | parois 3,6 mm, plancher 4 mm, couvercle 4,5 mm |
| Renforts | nervures de plancher et de couvercle, plaque de 6 mm et longerons autour des quatre boutons, colonnes jusqu'au plancher |
| Fixation de la carte | plots à insert à chaud M3 sous les trous H4 à H13, vis par le dessus |
| Couvercle | 4 vis M3 dans des plots intérieurs (aucune oreille extérieure), 5 appuis sans vis, quatre encoches de 14 × 2 mm pour un tournevis plat |
| Masse | environ 830 g de PLA plein (moins avec 20 % de remplissage) |

## Organes accessibles

| Fonction | Où | Détail |
|---|---|---|
| Arrêt d'urgence | bande est, x = 291, y = 40 | IDEC HW1B-V4F02-R (22 mm, 2 contacts NF), trou Ø22,7, bornes J18 et J19 |
| Marche | bande est, y = 74 | bascule E-Switch R1966ABLKBLKFF, découpe 19,4 × 13,2 mm, prise J32 |
| ARM | bande est, y = 106 | IDEC HW1B-M1F10-G, trou Ø22,7, prise J31 (parallèle sur SW2) |
| STOP | bande est, y = 138 | IDEC HW1B-M1F10-R, trou Ø22,7, prise J30 (parallèle sur SW1) |
| LED (D14 à D17) | couvercle | quatre trous carrés de 8 mm, une barre de lumière en PETG transparent (`voyants_PETG.stl`), inscriptions OK / ERR / ARM / RF |
| USB de la Nucleo | couvercle | fenêtre x 104 à 130, y 58 à 80 : le câble se branche directement sur le mini-USB de la Nucleo |
| BNC J6, J7, J21, J22, J23 | paroi nord | Amphenol B6252HB-NPP3G-50 horizontaux, fentes 13,6 × 16,5 mm |
| BNC J24 | paroi ouest | idem |
| SMA J1, J2 | paroi ouest | trous Ø11 |
| SMA J25 (contacteur de l'ampli) | paroi est | fente 11,5 × 14 mm |
| M8 J27 et J28 (arrêt d'urgence externe) | paroi sud | Amphenol LTW, fentes 8,7 × 11,5 mm, fiches de rebouclage |
| Jack 12 V J29 | paroi sud | PJ-102AH, fente 14,5 × 16,5 mm |

Les inscriptions gravées (0,6 mm, en anglais) sont générées par `outils/textes_boitier.py` à partir de `outils/textes.json`. Les couvercles sont exportés retournés (face gravée contre le plateau).

## Câblage

- **Arrêt d'urgence** : deux boucles normalement fermées, J18 (voie 1 vers STOP_N) et J19 (voie 2 vers l'arrêt du Tomco). Le bouton rouge a deux contacts NF indépendants : contact 1 en série dans la boucle de J18, contact 2 dans celle de J19. Les M8 externes sont en série avec eux ; une fiche de rebouclage ferme la boucle tant qu'aucun bouton externe n'est branché (boucle ouverte = arrêt). Les boucles restent indépendantes de bout en bout.
- **Alimentation** : jack 12 V (+) vers la bascule marche, puis J32 (+12V_IN) ; jack (−) vers GND.
- **Ouverture** : rien n'est soudé aux boutons du couvercle. Dévisser les 4 vis, débrancher J30, J31, J32 et les borniers J18 et J19.

## Composants à acheter

- Inserts à chaud M3 (laiton, trou de 4 mm) ; vis M3 fraisées 10 mm (couvercle), M3 × 8 (carte), M3 × 12 et écrous (joint de plancher).
- Boutons IDEC HW1B-V4F02-R, HW1B-M1F10-R, HW1B-M1F10-G ; bascule E-Switch R1966ABLKBLKFF.
- BNC Amphenol B6252HB-NPP3G-50, embases M8 Amphenol LTW avec fiches de rebouclage, jack PJ-102AH.
- PETG transparent pour `voyants_PETG.stl` (100 % de remplissage, plaque contre le plateau).

La liste complète est dans `fabrication/achats`.

## Thermique

U80 fournit au plus 0,5 A sous 6,5 V, soit environ 4 W dissipés. Avec 0,16 m² de surface et h = 7 W/m²K : environ +4 K sur le boîtier et +9 K d'air interne. U1 et U7 : au plus 0,8 W chacun. Le couvercle et l'air restent sous le ramollissement du PLA (55 à 60 °C). Évents : 15 fentes de 3 mm dans le couvercle, 16 dans le plancher, 4 mm de jeu sous le boîtier. Estimations, pas des mesures.

## À vérifier avant d'imprimer

1. Hauteurs d'axe des BNC, M8 et jack : non cotées sur les fiches, d'où les fentes ; à resserrer avec les pièces en main. Les ergots de canon des BNC J6/J7 et J22/J21 (20,4 mm de large pour un entraxe de 20,1 mm) sont à contrôler sur la fiche Amphenol.
2. Encombrement de la Nucleo (84 × 70 mm, 18,6 mm de haut, prise USB à l'est) : hypothèse.
3. Encoche anti-rotation des boutons IDEC (3,2 mm) et profondeur des poussoirs HW1B-M1F10 : le boîtier est prévu pour 50,2 mm sous le panneau.
4. Tenue mécanique des renforts autour des boutons : non testée (essai de coup à faire).
5. Distances d'isolement autour de la zone 140 V (J22, Q2 à Q5) : celles du PCB seulement.

## Fichiers

| Dossier | Contenu |
|---|---|
| `stl/` | pièces imprimables, `dimensions.json`, `plan.json`, `log_conception.txt` |
| `apercus/` | plans et vues 3D (PNG), STL d'aperçu |
| `outils/` | `build_boitier.mjs` (générateur), `export_pcb.py` (lecture du PCB), `pcb.json`, `plan.py`, `plan_en.py`, `render.py`, `textes_boitier.py`, `textes.json` |

Régénérer le boîtier après une modification de la carte, depuis la racine de `circuit_safety` :

```
cd hardware/board_safety
"C:/Program Files/KiCad/10.0/bin/python.exe" ../boitier/outils/export_pcb.py ../boitier/outils/pcb.json
cd ../boitier/outils
npm install
node build_boitier.mjs pcb.json ../stl
python render.py ../stl
python plan.py ../stl
python plan_en.py ../stl ../apercus/plan_top_view_en.png
```

Déplacer ensuite `plan_boitier.png`, `vue_*.png` et `apercu_*.stl` de `stl/` vers `apercus/`. Impression conseillée : PLA, 0,2 mm, 3 parois, remplissage 20 à 30 %, sans supports.
