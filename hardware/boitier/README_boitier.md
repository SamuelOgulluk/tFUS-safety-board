# Boîtier de la carte RF Safety (PLA) — révision 6 du 23 novembre 2026 (carte compactée, BNC J21/J23 sur le bord nord)

Conception **non imprimée, non essayée**. Les cotes viennent du PCB actuel (routage de Samuel inclus) et des modèles 3D KiCad. Les points à confirmer avant d'imprimer sont en fin de document.

![plan](apercus/plan_boitier.png)

## Vue d'ensemble

- Dimensions extérieures : environ **285 × 179 × 43 mm** (pieds compris). Le boîtier est volontairement grand : **15 mm de vide autour de la carte** (ouest, est ; 12 mm au nord) et une **soute de 58 mm à l'avant** pour les organes de face avant.
- **Aucune oreille extérieure** : les 10 vis M3 du couvercle sont dans des plots **à l'intérieur** du boîtier (inserts à chaud), le long des parois, à l'écart des composants.
- **Deux demi-boîtiers** (base et couvercle coupés à x = 145 mm) : chaque pièce fait 153 × 179 mm et tient sur un plateau de 220 × 220 mm. Les deux moitiés de base se boulonnent par 5 vis M3 + écrous dans les pieds (recouvrement de plancher de 10 mm) ; le couvercle a un recouvrement de 4 mm.
- **Solide** : parois 3,6 mm, plancher 4 mm, couvercle 4,5 mm ; nervures de plancher (3 × 4 mm) et nervures sous le couvercle (3 × 5 mm, 227 tronçons, évitement automatique des composants hauts) ; plots de carte Ø9 ; lèvre de centrage du couvercle.
- Carte vissée sur 4 plots (trous M3 existants H4 à H7), appuyée par 8 portées de bord ; 8 mm d'air sous la carte, 4 mm sous le boîtier.
- Volume plein de PLA : environ 830 g (base 257 + 241 g, couvercle 169 + 161 g), nettement moins avec 20 % de remplissage.

## Voyants : sur la carte (une seule carte)

Les quatre voyants sont maintenant **sur la carte de sécurité**, sans module séparé :

- **Circuit** (feuille `support_nucleo`) : un seul **74AHCT14** (SOIC-14, U107) dont 4 inverseurs pilotent des LED en puits de courant ; 4 résistances de 470 Ω (R212 à R215), un condensateur de 100 nF (C209) et le connecteur **J26** (JST PHD 2 × 4, pas 2 mm) qui emmène les paires anode/cathode vers les LED de face avant. Entrées à haute impédance : aucune charge utile sur les signaux de sécurité. Sans alimentation, aucune LED ne s'allume.
- **Carte agrandie vers le sud** : la carte devient un rectangle de **248 × 125,7 mm** (+16,3 mm, pas de languette ni d'excursion) ; le plan de masse B.Cu est prolongé. **J25** (SMA à bord de carte) a suivi le nouveau bord sud (16,3 mm plus bas) : ses deux liaisons sont à refaire.
- **Composants alignés** sur une seule rangée (axe y = 142 mm) : U107, C209, puis R212 à R215 au pas de 4 mm, tous dans la même orientation, et J26 à droite. Les voyants de face avant sont juste en dessous.
- **Placé, pas routé** : les composants sont posés et les liaisons restent en chevelu (environ 22 liaisons : alimentation +5 V, masse, nets `LED_*`, et les trois entrées `CLEAR_N`, `Blanking`, `RF_PRESENT`).

| LED | Allumée quand | Entrée |
|---|---|---|
| Verte « tout va bien » | `CLEAR_N` = 1 | U107 broche 1 |
| Rouge « défaut / pas prête » | `CLEAR_N` = 0 | sortie du 1er inverseur |
| Jaune « émission autorisée » | `Blanking` = 1 | U107 broche 5 |
| Bleue « RF présente » | `RF_PRESENT` = 1 | U107 broche 9 |

Elles peuvent s'allumer **en même temps**. J20 donne en plus les huit conditions séparées pour savoir **laquelle** manque. Références nouvelles : U107, J26, R212 à R215, C209 (les R206 à R211 et C208 sont tes ajouts dans le schéma, pas encore dans le PCB).

## BNC J6, J7, J22, J24 : horizontaux sur le bord de la carte (posés, à router)

Empreinte **TE Connectivity 1478035** : J6, J7, J22 sur le bord nord, J24 sur le bord ouest, canon à 8,4 mm hors de la carte. Dans le boîtier, leur canon passe dans un trou Ø17,6 de la paroi (la paroi est à 6,6 mm du bout du canon : la fiche entre sans gêne). **16 liaisons à refaire** : voir `essai_bnc_horizontaux/LIAISONS_A_REFAIRE.md`. J21 et J23 sont maintenant eux aussi horizontaux sur le bord nord (x = 237,0 et 261,3 mm), avec le même modèle.

## Boutons et organes accessibles

| Fonction | Où | Détail |
|---|---|---|
| **ARRÊT D'URGENCE** | face avant, x = 90 | **bouton coup de poing rouge Ø30 à verrouillage**, trou Ø22,5, **2 contacts NF** |
| **STOP** | couvercle, bande est | **IDEC HW1B-M1F10-R** (poussoir 22 mm rouge), trou Ø22,7, prise **J30** (parallèle sur SW1) |
| **ARM** | couvercle, bande est | **IDEC HW1B-M1F10-G** (poussoir 22 mm vert), trou Ø22,7, prise **J31** (parallèle sur SW2) |
| **Marche** | face avant, x = 58 | poussoir lumineux Ø16 mm à accrochage, 12 V, ≥ 2 A, en série sur l'entrée 12 V |
| **LED** (4) | face avant, x = 206 à 239 | trous Ø8 (supports à bague) : vert, rouge, jaune, bleu, devant J26 |
| **USB (Nucleo)** | couvercle, au-dessus du connecteur | **fenêtre de 17 × 14 mm** (x 106 à 123, y 62 à 76) pour brancher le câble directement dans le **mini-USB de la Nucleo** (plus de prise USB-A de panneau). Position du connecteur **estimée** d'après la vue 3D : à vérifier. |
| **Arrêt d'urgence externe voie 1 / 2** | face avant, x = 119 et 135 | embases M8 (Ø8,3) en série avec le bouton rouge, avec fiche de rebouclage |
| **Entrée 12 V** | face avant, x = 156 | jack coaxial 5,5 / 2,1 mm de panneau |
| **BNC J6, J7, J21, J22, J23** | paroi nord | horizontaux, trous Ø17,6 |
| **BNC J24** | paroi ouest | horizontal, trou Ø17,6 |
| **SMA J1, J2** | paroi ouest | trous Ø11 (le bout du connecteur est à 2 mm de la paroi) |
| **SMA J25** | poche au sud-est (le SMA dépasse de 12 mm du nouveau bord) | trou Ø11 |

La soute fait 58 mm : un corps de bouton coup de poing de **55 mm au plus** convient.

## Câblage de l'arrêt d'urgence

La carte a deux boucles normalement fermées : **J18** (voie 1 → STOP_N) et **J19** (voie 2 → arrêt du Tomco). Le bouton rouge a deux contacts NF indépendants : contact 1 en série dans la boucle de J18, contact 2 dans celle de J19 ; les embases M8 externes sont en série avec eux (fiche de rebouclage tant qu'aucun bouton externe n'est branché : une boucle ouverte = arrêt). Les boucles restent indépendantes de bout en bout.

## Câblage de l'alimentation

Jack 12 V (+) → poussoir marche → **J4 broche 2** (+12V_IN) ; jack (−) → **J4 broche 1** (GND). Anneau lumineux du poussoir entre sa sortie et le (−). USB : prise de panneau → mini-B de la Nucleo (à l'est du support, environ x = 104).

## Composants à acheter

- Inserts à chaud M3 (laiton, trou de 4 mm) : 19 pour le couvercle, 4 pour la carte. Vis M3 fraisées 10 mm (couvercle), M3 × 8 (carte), M3 × 12 + écrous (5, joint de plancher).
- Bouton d'arrêt d'urgence Ø22 mm, coup de poing rouge Ø30, à verrouillage, 2 contacts NF (corps ≤ 55 mm) ; poussoir lumineux Ø16 mm à accrochage 12 V.
- 4 supports de LED 5 mm à bague (vert, rouge, jaune, bleu) et un cordon JST PHD 2 × 4 (pas 2 mm) vers J26.
- Prise USB-A de panneau avec câble vers mini-B ; 2 embases M8 + 2 fiches de rebouclage ; jack coaxial 5,5 / 2,1 mm de panneau.
- BNC coudés **TE 1478035** × 4 (à la place des 031-5539 pour J6, J7, J22, J24).

## Thermique

U80 fournit au plus 0,5 A sous 6,5 V = 3,25 W, soit environ **4 W** dissipés (borne du schéma). Surface du boîtier fermé environ 0,16 m² ; avec h = 7 W/m²K : **+4 K** sur le boîtier et environ **+9 K** d'air interne à 4 W. U1 et U7 : au plus 0,8 W chacun, environ +45 K sur le composant : couvercle et air restent bien sous le ramollissement du PLA (55 à 60 °C). Évents : 15 fentes de 3 mm dans le couvercle, 16 dans le plancher, 4 mm de jeu sous le boîtier. Estimations, pas des mesures.

## À vérifier avant d'imprimer

1. **Hauteur des BNC verticaux J21 et J23 (031-5539)** : 16 mm (plan Amphenol non obtenu). **BNC horizontaux** : axe à 7,9 mm et canon à 8,4 mm du bord (hypothèses) ; brochage de la pièce TE à contrôler sur sa fiche.
2. **Encombrement de la Nucleo** : 84 × 70 mm à partir de x = 24, 18,6 mm de haut, prise USB à l'est (hypothèse).
3. **Tailles de trous** de la face avant (USB, M8, jack, bague de LED, Ø22,5 du coup de poing) : génériques ; à ajuster aux pièces achetées (`items` dans le script).
4. **SMA** : axe à 0,4 mm au-dessus de la carte, trous Ø11. **Poussoirs STOP / ARM** : centres déduits des modèles 3D.
5. Distances d'isolement autour de la zone 140 V (J22, Q2 à Q5) : celles du PCB seulement.
6. Le paquet de fabrication `fabrication_20261120_rails` est périmé : nouveau contour de carte (rectangle agrandi), J25 déplacé, nouveaux BNC, nouveaux composants. À régénérer après ton routage.

## Fichiers

`stl/` (pièces imprimables, couvercles déjà retournés), `apercus/` (plan, vues 3D), `outils/` (générateur `build_boitier.mjs`, lecture du PCB, rendus), `essai_bnc_horizontaux/`, `log_conception.txt`.

Regénérer : `python export_pcb.py` dans `hardware/board_safety/` (Python de KiCad), puis `npm install` et `node build_boitier.mjs pcb.json sortie` dans `outils/`. Impression conseillée : PLA, 0,2 mm, 3 parois, remplissage 20 à 30 %, sans supports.


## Révision 6 (23 novembre 2026, soir)

- La carte a été **recadrée** : 248,1 × 114,8 mm (bord sud remonté de 150,0 à 139,0 mm) ; J25 a suivi (y = 136,46 mm).
- **J21 et J23** passent du BNC Amphenol vertical au **TE 1478035 horizontal** sur le bord nord : leurs trous de couvercle et leurs collerettes disparaissent, deux trous Ø17,6 s'ajoutent dans la paroi nord. Les BNC (J6, J7, J21, J22, J23, J24) sont donc tous du même modèle.
- Boîtier régénéré à partir de `outils/pcb.json` (export de la carte actuelle par `outils/export_pcb.py`) : **285 × 179 × 43 mm**, moitiés de 153 × 179 mm. Deux vis de couvercle déplacées (plot nord x = 245 supprimé, un plot ajouté dans la soute), car les BNC occupent le bord nord de x = 229 à 269.
- Ce qui reste **supposé** : hauteur de l'axe des BNC et dépassement du canon, positions de l'entrée de la face avant par rapport à J26.

- **Prise USB-A de panneau supprimée** (23/11, soir) : le câble se branche directement sur la prise USB de la Nucleo, par une fenêtre du couvercle. La prise de la Nucleo F401RE est une **mini-USB type B** (manuel UM1724), pas une micro-USB. Elle regarde vers l'est, à l'intérieur du boîtier : la fiche doit entrer horizontalement, avec seulement environ 7 mm de dégagement sous le couvercle ; si la fiche est trop haute, il faudra un câble à fiche coudée ou un adaptateur de panneau.
- **Nucleo dans le boîtier** : hauteur supposée 18,6 mm (supports 8,5 mm + carte + embases Arduino) pour 21 mm sous le couvercle, soit 2,4 mm de marge ; les nervures de couvercle évitent le bloc Nucleo.

## Révision 7 (23 novembre 2026, nuit)

- **Voyants soudés sur la carte** : J26 est remplacé par quatre LED traversantes de 5 mm (D14 à D17) ; elles s'allument au travers du **couvercle** (trous Ø5,4 avec conduit de lumière descendant sur la LED), étiquetées OK / ERR / ARM / RF. Plus aucun trou de voyant en face avant.
- **Plus de poche au sud** : J25 (SMA du contacteur) passe sur le bord est ; son trou est dans la paroi est. Le boîtier est un rectangle principal plus la soute de face avant.
- **Boutons STOP et ARM** : les deux poussoirs imprimés (tige + chapeau) sont maintenant représentés en place dans l'aperçu : les chapeaux dépassent du couvercle (ce ne sont plus de simples trous).
- **Inscriptions gravées** (0,6 mm, police Arial gras, générées par `outils/textes_boitier.py`) : STOP, ARM et les voyants sur le couvercle ; GATE IN, GATE OUT, TRANSDUC., AMPLI, CHARGE sur la paroi nord ; J1 INC, J2 REF, ENTREE TR sur la paroi ouest ; CONTACTEUR sur la paroi est ; MARCHE, ARRET URGENCE, EXT 1, EXT 2, 12 V sur la face avant.
- **Le PCB préparé** (LED et J25 déplacé) est dans `essai_leds_j25/` : KiCad était ouvert, je n'ai pas écrit dans le fichier du projet (voir `essai_leds_j25/LISEZMOI.md`). Le boîtier est généré pour cette disposition.

## Révision 8 (23 novembre 2026, nuit)

- **10 vis de couvercle** au lieu de 19 (3 au nord, 2 à l'ouest, 1 à l'est, 1 au sud-est, 3 dans la soute), toujours dans des plots internes et à l'écart des composants.
- **Plus de poussoirs imprimés** (les pièces `poussoir_*.stl` sont supprimées). STOP et ARM sont de **vrais boutons de panneau Ø16 mm** montés dans des trous de Ø16,2 mm du couvercle, avec les inscriptions STOP / ARM gravées au-dessus. Ils sont **déplacés** vers l'emplacement libre le plus proche (STOP à x = 198, y = 98 ; ARM à x = 134, y = 68), car le corps d'un bouton (≈ 19 mm sous le couvercle) ne peut pas passer au-dessus des composants de la carte.
- **Câblage** : chaque bouton se soude par deux fils sur les deux pastilles du poussoir correspondant de la carte (SW1 = STOP / DISARM, SW2 = MANUAL ARM), en parallèle ; les poussoirs de la carte restent utilisables pour les essais.
- **À vérifier** : référence exacte des boutons (diamètre de montage, profondeur du corps ≤ 19 mm sous le couvercle, épaisseur de panneau 4,5 mm), à choisir avant d'imprimer.

## Révision 9 (23 novembre 2026, nuit)

- **Plus d'excroissance** : le boîtier est un **rectangle simple de 285 × 179 × 43 mm** (la soute en saillie et la poche du SMA ont disparu). Il reste une bande vide de 45 mm au sud de la carte.
- **Arrêt d'urgence et bouton marche à la verticale**, sur le couvercle, dans cette bande : trou Ø22,5 pour un **bouton d'arrêt d'urgence compact (corps ≤ 28 mm sous le panneau, 2 contacts NF)** à x = 105 ; trou Ø16,2 pour le bouton marche à x = 60 ; inscriptions MARCHE / ARRET URGENCE gravées. Hauteur utile sous le couvercle dans la bande : 30 mm.
- **Reste en face avant** (paroi sud, profondeur ≤ 22 mm) : les deux embases M8 des arrêts d'urgence externes (EXT 1, EXT 2) et le jack 12 V, câblés vers J18, J19 et J4. Ils n'ont pas été mis sur la carte : ses bords sont tous occupés (BNC et SMA, composants en bord est). La bibliothèque KiCad contient une embase M8 3 broches coudée (Amphenol M8S-03PMMR-SF8001) et plusieurs jacks CUI PJ-102AH si tu libères un bord.

## Révision 10 (23 novembre 2026, nuit) : boîtier facile à ouvrir, M8 et jack sur la carte

- **Ouverture facile** : rien n'est soudé aux boutons du couvercle. Chaque bouton monté sur le couvercle a une **prise débranchable sur la carte** : J30 STOP_BTN (parallèle sur SW1), J31 ARM_BTN (parallèle sur SW2), J32 PWR_BTN (en série entre le jack et la carte) en **JST XH 2 broches**, et les contacts de l'arrêt d'urgence vont sur J18 / J19, devenus des **borniers enfichables** (Phoenix MC 3,81 mm). Prévoir des fils assez longs pour poser le couvercle à côté de la base. Les LED sont soudées sur la carte et la lumière passe par un conduit : le couvercle se retire sans rien débrancher pour elles.
- **Carte prolongée de 26 mm vers le sud** (bord à y = 165 mm, 248 × 141 mm) pour recevoir, faces vers le sud : embases M8 J27 / J28 (en série dans les boucles d'arrêt d'urgence ; une fiche de rebouclage ferme la boucle), jack 12 V J29, SMA J25 ; les prises J30 à J32 sont à y = 150 mm.
- **Boîtier** : 315 × 175 × 43 mm. Les trous M8 (Ø8,3), jack (Ø11) et SMA (Ø11) sont dans la paroi sud, avec leurs inscriptions ; plus rien en face avant. Les boutons verticaux d'arrêt d'urgence (Ø22,5) et marche (Ø16,2) sont dans une **bande vide de 45 mm à l'est**, où le corps du bouton descend jusqu'au plancher.
- **À vérifier** : hauteurs d'axe des M8 (6 mm) et du jack (5,5 mm) au-dessus de la carte, recul de 8 mm des embases par rapport au bord, références des boutons et des fiches.
- **PCB** : aucune piste n'a été routée. Seules les pistes directes des deux boucles d'arrêt d'urgence ont été retirées (5 sur J18 / R162, 4 sur J19 / U4), car la boucle passe maintenant par les M8 : elles sont à refaire à la main, avec les liaisons des nouvelles prises et connecteurs.

## Révision 11 (23 novembre 2026, nuit) : BNC du bord nord espacées et groupées par paires

- J6 (TX GATE IN) et J7 (TX GATE OUT) forment une paire ; J22 (TO TRANSDUCER) et J21 (FROM AMPLI) en forment une autre ; J23 (DUMMY LOAD) est seule à l'est. Nouvelles positions x : 171,5 / 191,6 / 217,4 / 237,5 / 261,3 mm, soit des écarts entre boîtiers de 5,0 | 10,7 | 5,0 | 8,7 mm (avant : 13,0 | 3,1 | 2,4 | 9,2 mm). Le trou de fixation H4 (x 246,5 à 253,5) et le connecteur J9 (jusqu'à x = 162) empêchent d'aller plus loin.
- Le petit groupe logique de la gate (U27, R35 à R38, C65) occupait la place de J7 : il a été décalé de (−11,6 ; +9,8) mm, sous J6. Les parois du boîtier et les trous des BNC suivent automatiquement les nouvelles positions.
- **Aucune piste n'a été routée.** Les anciennes pistes de ces BNC et du groupe déplacé passent maintenant sous les nouvelles pastilles : le DRC signale environ 33 erreurs nouvelles (courts-circuits et dégagements HV de 1,25 mm sur les pastilles GND de J6, J7 et J22, J21) qui disparaîtront en refaisant ces liaisons.

## Révision 12 (23 novembre 2026, nuit) : voyants en PETG, fixation de la carte, ouverture

- **Voyants** : trous de Ø8,0 dans le couvercle (avant Ø5,4) et **conduit de lumière en PETG transparent** `stl/voyant_PETG.stl` (à imprimer en 4 exemplaires, 100 % de remplissage, buse 0,4 ; PETG naturel/transparent) : tige Ø7,7 × 14,1 mm avec collerette Ø9,4 mm, trois nervures de serrage de 0,25 mm sur la hauteur du couvercle (ajustement serré, on l'enfonce par le dessus et il ne peut pas tomber dans le boîtier). Il descend à 0,8 mm au-dessus de chaque LED. Une goutte de colle cyanoacrylate ou de silicone transparent le bloque définitivement si besoin.
- **Fixation de la carte** : la carte n'avait que 4 trous M3, tous à l'est (x ≥ 193 mm), donc sa moitié ouest ne tenait que sur des portées de bord. Six trous M3 ont été ajoutés (H8 à H13, en x = 45, 66, 100, 150, 202, 240 mm ; y = 133 à 150 mm). Le boîtier a maintenant **10 plots à insert à chaud M3** sous la carte, vissés par le dessus. La zone de la Nucleo (x 22 à 110, y 25 à 100) n'a pas de vis (la Nucleo gênerait l'accès) : la carte y repose sur les portées de bord.
- **Ouverture** : 4 vis M3 de couvercle visibles sur le dessus, deux moitiés de couvercle avec recouvrement de 4 mm, jeu de 0,25 mm sur la lèvre de centrage, et **quatre encoches** de 14 × 2 mm sous le bord du couvercle (nord : x = 60 et 110 ; sud : x = 30 et 200) pour glisser un tournevis plat. Ordre : dévisser les 4 vis, débrancher les prises J30 (STOP), J31 (ARM), J32 (marche) et les borniers J18 / J19 (arrêt d'urgence), puis soulever chaque moitié. Les LED ne se débranchent pas : leur conduit reste dans le couvercle.
- **Alimentation de l'ampli** : la sortie est J25, le SMA gravé **ALIM AMPLI** sur la paroi sud (contact sec du photoMOS U106 vers le contacteur externe, voir `documentation/canal_coupure_alimentation_ampli_20261113.md`).

## Révision 13 (23 novembre 2026, nuit) : voyants à trous carrés et barre PETG unique

- Les quatre trous de voyant sont maintenant **carrés (8,0 × 8,0 mm)**, au pas de 10 mm, avec une bague de guidage carrée de 10 × 10 mm sous le couvercle.
- **Une seule pièce transparente** `stl/voyants_PETG.stl` (remplace `voyant_PETG.stl`, à imprimer en un exemplaire, PETG transparent, 100 % de remplissage, plaque contre le plateau) : une plaque de 43,4 × 9,8 × 1 mm qui se pose **sur le couvercle et recouvre les quatre trous**, avec quatre conduits carrés de 7,7 mm (14,1 mm de long) qui descendent à 0,8 mm au-dessus des LED. Deux nervures de serrage par conduit ; trois rainures de 0,6 mm entre les voyants limitent le passage de la lumière d'une LED à l'autre dans la plaque. On l'enfonce par le dessus ; une goutte de colle transparente la fixe définitivement.

## Révision 14 (23 novembre 2026, nuit) : 4 vis de couvercle seulement

- **4 vis M3** ferment le couvercle (deux par moitié) : (x = 40 ; nord) et (45 ; sud) pour la moitié ouest, (277,5 ; nord) et (160 ; sud) pour la moitié est. Chacune se visse dans un insert à chaud M3 d'un plot.
- **7 appuis supplémentaires sans vis** (plots pleins qui touchent le dessous du couvercle) : (156 ; nord), deux sur le bord ouest, deux sur le bord est, deux au sud : ils empêchent le couvercle de fléchir, sans trou ni insert.
- Les boutons, la barre de LED et les inscriptions ne changent pas de place.

## Révision 15 (23 novembre 2026, nuit) : bande sud de la carte raccourcie

- La bande ajoutée au sud pour les connecteurs (26 mm) avait plus de place que nécessaire : M8 J27 / J28, jack J29, SMA J25, prises J30 à J32 et trous H11 à H13 sont remontés de 10 mm, et le bord sud de la carte passe de y = 165 à **155 mm** (carte de 248 × 131 mm). Aucune erreur DRC nouvelle ; rien n'est routé.
- Boîtier régénéré (parois, trous des M8 / jack / SMA et plots suivent la carte) : environ 315 × 168 mm.

## Révision 16 (23 novembre 2026, nuit) : bande sud encore raccourcie

- M8 J27 / J28, jack J29 et SMA J25 remontés de 8 mm, H11 déplacé en (35 ; 141), bord sud de la carte à **147 mm** (carte de 248 × 123 mm). Aucune erreur DRC nouvelle ; rien n'est routé. Boîtier régénéré.

## Révision 17 (23 novembre 2026, nuit) : boutons IDEC 22 mm dans la bande est, boîtier rehaussé

- **Choix des boutons** (catalogue IDEC série HW lu : pages A-79 et A-80 ; fiche dimensionnelle) : arrêt d'urgence **HW1B-V4F02-R** (22 mm, tête Ø40, 2 NC), poussoirs **HW1B-M1F10-R** (STOP) et **HW1B-M1F10-G** (ARM), maintenu **HW1B-A1F10-G** (marche, suffixe A1 à confirmer). Fiche IDEC : trou Ø22,3 (+0,4), panneau de 0,8 à 6 mm (couvercle 4,5 mm), profondeur de l'arrêt d'urgence **50,2 mm** (1 ou 2 blocs), bornes à vis M3,5. Le coffret FB1W (76 × 76 × 59,5 mm) de l'ancienne liste ne se fixe pas dans le couvercle : il est remplacé.
- **Pourquoi la hauteur change** : ces boutons descendent d'environ 50 mm sous le panneau ; STOP et ARM ne pouvaient plus rester au-dessus de la carte. Les **quatre boutons** sont maintenant dans la **bande est** (hors carte) : arrêt d'urgence x = 291, y = 40 ; marche x = 294, y = 80 ; ARM y = 111 ; STOP y = 142 (trous Ø22,7, étiquettes gravées). Espacement des poussoirs : 31 mm (la fiche demande 30 mm au minimum).
- **Hauteur sous le couvercle** : 21 → **46 mm**. Le boîtier fait environ **315 × 168 × 68 mm** (pieds et couvercle compris). Le fond du corps des boutons est à 9,9 mm au-dessus du plancher, ce qui laisse de la place pour les fils. La barre de LED PETG est plus haute en conséquence (conduits de 39 mm).
- Un contrôle automatique vérifie que le corps de chaque bouton (carré de 30 mm, 50,2 mm sous le panneau) ne touche ni la base ni un composant : aucune collision.
- Retirés : les appuis de couvercle sans vis de la bande est, et les portées de bord est raccourcies (la bande doit rester libre).
- **Incertitudes** : la profondeur des poussoirs HW1B-M1F10 (page A-116 du catalogue) n'a pas été lue ; le boîtier est prévu pour 50,2 mm par prudence. Origine exacte de la cote de 50,2 mm (face avant du panneau ou face arrière) non précisée dans le texte extrait : on a pris le cas le plus défavorable. La largeur du corps (30 mm) est supposée. Les références Omron A16 envisagées avant sont abandonnées, faute de documentation lisible.
- Liste d'achat : `fabrication/achats/BOM_achat_safety_20261123.xlsx` (lignes jaunes ajoutées ou modifiées).

## Révision 18 (23 novembre 2026, nuit) : axe des BNC corrigé, vérification de la liste d'achat

- **Axe des BNC horizontaux** : lu sur le plan client TE du **1-1478035-0** (révision B1) : hauteur totale 18,6 mm, rayon du canon 5,5 mm, donc axe à environ **13,1 mm** au-dessus de la carte (l'hypothèse précédente était 7,9 mm). Les trous Ø17,6 de la paroi nord et ouest sont remontés d'autant ; boîtier régénéré. Lecture faite sur l'image du plan : à recouper avec le modèle 3D TE.
- **TE 1-1478035-0 est marqué « Obsolete » sur la page TE** (d'autres sites le disent en production) : à vérifier avant d'imprimer ou de commander.
- Liste d'achat : voir `fabrication/achats/BOM_achat_safety_20261123.xlsx`, feuille « Verification 23-11 ».

## Révision 19 (23 novembre 2026, nuit) : BNC Amphenol B6252HB-NPP3G-50

- Les 6 BNC (J6, J7, J21, J22, J23 au nord, J24 à l'ouest) passent du TE 1-1478035-0 (obsolète chez TE) à l'**Amphenol RF B6252HB-NPP3G-50** (empreinte KiCad `BNC_Amphenol_B6252HB-NPP3G-50_Horizontal`), dans le PCB **et** les schémas (champs MPN / valeur mis à jour ; sauvegardes dans `documentation/archives/avant_bnc_amphenol_20261123/`). Script : `hardware/tools/swap_bnc_amphenol_20261123.py`. Aucun routage.
- **Positions** : broche d'âme des BNC du nord à y = 37,71 mm (canon de 33,5 mm : il dépasse de 20 mm du bord nord, y du bout = 4,2 mm) ; J24 à x = 38,45 mm (dépasse de 16 mm). Les x des cinq BNC du nord ne changent pas. Quatre essais (dépassement de 8,4 à 20 mm) : seul 20 mm n'engendre aucun chevauchement de composants ; avec 8,4 mm, le corps entrait dans Q7 et dans le petit groupe de la gate.
- **Boîtier** : jeu nord 12 → **15,8 mm** (le bout du canon dépasse de 0,6 mm de la face extérieure de la paroi) ; axe des trous des BNC à **7,1 mm** au-dessus de la carte (modèle 3D Amphenol ; la valeur de 13,1 mm de la révision 18 était celle du TE) ; hauteur du BNC 19,4 mm. À l'ouest, le bout du canon est à 1,0 mm à l'intérieur de la paroi (jeu inchangé de 15 mm).
- **DRC** : 165 violations contre 147 avant (anciennes pistes sous les nouvelles pastilles des BNC, 4 trous de via trop proches des pastilles de J7 : à refaire en routant) ; aucune collision de composants ; parité schéma/PCB inchangée (22 points déjà présents) ; ERC : 3 avertissements déjà connus.
- **À vérifier** : le modèle 3D donne des ergots de canon de 20,4 mm de large pour un entraxe de 20,1 mm (J6/J7 et J22/J21) : la fiche Amphenol doit trancher ; sinon écarter ces BNC d'environ 0,5 mm.

## Révision 20 (23 novembre 2026, nuit) : bord sud de la carte à 140 mm, trous H8 et H10 supprimés

- **Bord sud** : y = 147,05 → **140,04 mm** (J25, le SMA à bord de carte, est à 137,5 mm : son origine doit être à 2,54 mm du bord). La carte fait maintenant 248 × 115,8 mm. La ligne du bord est était décalée de 8,46 mm vers le sud (de 32,72 à 155,51) : remise de 24,26 à 140,04, le contour est de nouveau fermé (2 erreurs « contour invalide » en moins).
- **Trous M3** : H8 et H10 supprimés ; H11 → (42,5 ; 136), H12 → (169 ; 136), H13 → (240 ; 136) pour rester à plus de 1 mm du nouveau bord. Il reste 11 trous (H1 à H3 M2 pour la Nucleo, H4 à H7, H9, H11 à H13 M3).
- **J29 (jack 12 V)** remonté de 6,3 mm (origine (52,5 ; 131,7)) : ses pastilles étaient à 145,3 mm, hors du nouveau bord.
- Plans de la couche 3 (In2) et de la face B ramenés au nouveau bord et re-remplis.
- **À router ou corriger à la main** : 18 pistes et vias du bandeau sud (y de 140,5 à 144,5 mm) sont maintenant au bord ou hors de la carte (LED_FAULT_N, ESTOP1_A/B, ESTOP2_A, TOMCO_AUX5_AU, +12V_IN, GND…) ; le jack J29 déplacé chevauche deux pistes de la couche 2 (+12V_JACK, PA_PWR_REQ) et laisse trois pistes en l'air.
- Boîtier régénéré (jeu sud de 15 mm inchangé : environ 315 × 156 mm) : vis de couvercle sud déplacées en x = 30 et x = 175 (elles étaient trop près de J29 et J28), appui du sud en x = 235, boutons de la bande est remontés (marche y = 74, ARM y = 106, STOP y = 138).

## Révision 21 (24 novembre 2026) : borniers à vis pour l'arrêt d'urgence, textes de J16, nomenclature

- **J18 (CH1) et J19 (CH2)** : l'embase Phoenix MC 1,5/2-G-3,81 + fiche enfichable est remplacée par un **bornier à vis horizontal fixe, Phoenix MKDS 1/2-3,81 (1727010)**. Même pas (3,81 mm) et mêmes pastilles : aucune piste n'est touchée. Le fil entre parallèlement à la carte par le **sud** pour J19 et par l'**ouest** pour J18 (côtés libres : au nord de J19 il y a J13, à l'est SW1, à l'ouest U4). L'empreinte de la bibliothèque a l'entrée de fil du côté −y : une variante retournée est créée dans `hardware/board_safety/Safety.pretty` (`TerminalBlock_Phoenix_MKDS-1-2-3.81_Horizontal_EntreePlusY`). Reste le **symbole du schéma** à pointer sur cette empreinte (J18 dans `interverrouillage`, J19 dans `interface_tomco`) : fait dès que l'éditeur de schéma est fermé.
- **LED** : restent en place (demande de l'utilisateur). Il y a 6 mm entre le bornier de J19 et la LED D16 : le fil entre par le sud, entre D15 et D16.
- **J16** : le nom de chaque broche est écrit en vertical sous la barrette (1 NC, 2 GND, 3 GAIN_J1_ACT, 4 GAIN_J2_ACT, 5 OV2_TRIP_MON, 6 GND).
- **Nomenclature** : `fabrication/achats/BOM_achat_safety_20261124.xlsx` (nouvelle feuille « Fiches de cablage » : pour chaque prise, ses broches et ce qu'il faut y brancher). J18 et J19 : MKDS 1/2-3,81 ; fiche enfichable 1803578 retirée ; fiches M8 femelles Amphenol LTW 8P-03BFFB-SL7001 ajoutées ; boîtiers XH portés à 4 (un strap pour J32).
- Boîtier régénéré à partir du PCB actuel (aucun avertissement).

## Révision 22 (24/11/2026)
- **Repère corrigé** : le modèle était construit dans le repère KiCad (y vers le sud), donc en image miroir. Un miroir en y est maintenant appliqué à l'export : les textes se lisent correctement depuis l'extérieur et le nord est en haut. Les couvercles restent exportés retournés (face gravée contre le plateau).
- **Inscriptions en anglais** : STOP, ARM, E-STOP, POWER, OK / ERR / ARM / RF, GATE IN, GATE OUT, TRANSDUCER, AMPLIFIER, LOAD, J1 FWD, J2 REV, TR INPUT, AMP POWER, EXT 1, EXT 2, 12 V. Le texte « E-STOP » est au nord du bouton d'arrêt d'urgence ; « POWER » a été décalé pour ne plus être coupé par le trou du bouton.
- **Renforts contre les coups (poing sur l'arrêt d'urgence)** : plaque locale de 6,0 mm autour des quatre boutons (maximum admis par les boutons HW), deux longerons de 10 mm de profondeur de part et d'autre des colonnes de boutons, et 10 colonnes de 8 x 8 mm descendant jusqu'à 0,3 mm du plancher (deux colonnes omises : collision avec la base). Non testé mécaniquement : le couvercle reste en PLA imprimé ; un essai de chute ou de coup est à faire avant usage.
- U4 (AQZ197) : hauteur de 20,5 mm prise en compte dans pcb.json.

## Révision 23 (24/11/2026) : fentes et boutons
- **Trous en fentes (un peu trop grandes, tolérance sur la hauteur d'axe) d'après les fiches** : BNC B6252HB (fût 1/2-28 UNEF, trou recommandé Ø12,83 mm, panneau 5 mm max) : fente 13,6 x 16,5 mm ; M8 Amphenol LTW (découpe Ø8,1, panneau 2 à 4 mm) : fente 8,7 x 11,5 mm ; jack PJ-102AH (axe à 6,5 mm au-dessus de la carte, la fiche doit entrer dans la paroi) : fente 14,5 x 16,5 mm ; SMA : fente 11,5 x 14 mm. Hauteurs d'axe du BNC et du M8 non cotées sur les fiches : d'où les fentes ; à resserrer pour la V2 quand les pièces et la carte seront en main.
- **Boutons 22 mm** : plaque de 6,0 mm autour de chaque trou (maximum admis par les IDEC HW), **encoche anti-rotation** de 3,2 mm au nord de chaque trou (cote à vérifier sur la fiche IDEC), longerons de renfort à 19 mm de l'axe pour laisser l'écrou de blocage accessible. Les boutons se montent couvercle ouvert, par l'intérieur, avant d'assembler le boîtier.
- Étiquette « 12 V » remontée au-dessus de la fente du jack.
