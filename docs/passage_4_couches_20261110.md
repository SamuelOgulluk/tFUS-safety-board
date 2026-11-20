# Passage en 4 couches et connecteurs coax RF (10 novembre 2026)

Sauvegarde avant modification : `archives/avant_coax_rf_20261110/` (avant les BNC) et `archives/avant_4couches_20261110/` (avant les 4 couches).
Copies de travail : `hv_copie_20261110/coax_v1/` et `hv_copie_20261110/l4/`.

## 1. Connecteurs RF de puissance en BNC

- J21 (entree ampli), J22 (sortie transducteur) et J23 (charge 50 ohm) passent du bornier Phoenix 5,08 mm au BNC vertical Amphenol 031-5539 (meme empreinte que J6/J7).
- J24 (prise de l'ampli) est supprime : le drain de Q7/Q8 est relie directement a J21 par une piste (net `RF_AMP_IN`, ancien `Net-(J21-In)`). Plus de fil externe.
- Les champs MPN / fabricant de J21 et J22 sont mis a jour (031-5539, Amphenol RF).
- Les deux broches du BNC sont a 2,54 mm (0,94 mm entre pastilles) : la regle `HV_1p25` est donc assouplie a 0,9 mm uniquement entre les broches d'un meme connecteur J21 / J22 (regle `BNC_pin_spacing` dans `board_safety.kicad_dru`). Les pistes gardent 1,25 mm vers la masse.
- Pistes RF larges (1,5 mm) avec un court bout de 0,9 mm a la sortie de la broche 1 pour respecter 1,25 mm vers la broche 2 (masse).

## 2. Empilement 4 couches

| Couche | Role |
|---|---|
| 1 `F.Cu` | composants et signaux |
| 2 `In1.Cu` | signaux (et quelques liaisons +3,3 V / +5 V qui debordent) |
| 3 `In2.Cu` | plans d'alimentation : +5 V a gauche (x < 116 mm), +3,3 V a droite |
| 4 `B.Cu` | plan de masse GND continu |

- Tous les vias (454) traversent toutes les couches : aucun via borgne ou enterre, donc aucun via 2-3 seul.
- Les pistes qui etaient sur `B.Cu` sont passees sur `In1.Cu`. Les pistes GND de `B.Cu` sont supprimees (le plan les remplace).
- 102 segments de +3,3 V / +5 V devenus inutiles sur `In1.Cu` sont supprimes ; les 12 liaisons qui traversent la frontiere entre les deux plans restent en pistes.
- R162, R163 et C163 (qui etaient sous la carte) sont passes sur le dessus.
- 1170 segments de signal elargis (jusqu'a 0,4 mm), en gardant au moins 0,25 mm vers les autres cuivres.

## 3. Etat des controles

DRC identique a l'etat precedent (14 isolations, 10 bord de cuivre, 1 percage, via/piste en l'air deja presents), 0 element non relie, 0 ecart de parite avec le schema.

## 4. Non fait

- Reduire les changements de couche (vias) : demande un re-routage complet.
- Deplacer des blocs sous le Nucleo (zone de gauche vide).
- Monter la regle d'isolation generale a 0,25 mm : environ 500 endroits du routage d'origine sont entre 0,20 et 0,25 mm.
- Les signaux de la couche 2 ont pour plan de reference voisin le plan +5 V / +3,3 V (coupe vers x = 116 mm) et non la masse.

## 5. Reprise des plans et nettoyage (10 novembre 2026, soir)

Sauvegarde avant cette reprise : `archives/avant_nettoyage_plans_20261110/`.

- GND, +3,3 V et +5 V : toutes les pistes entre broches sont supprimees ; chaque broche CMS a son propre via vers le plan (via a cote de la broche, piste courte). Les broches traversantes se raccordent directement au plan.
- Plan couche 3 : +5 V dans la zone analogique a gauche, un bloc +5 V en bas au centre, +3,3 V partout ailleurs ; quelques broches +5 V isolees restent reliees par de courtes pistes sur la couche 2.
- Doublons : 163 segments superposes a un autre du meme net supprimes, 7 vias en double fusionnes, quelques pistes en l'air supprimees.
- Angles : 2 angles droits transformes en 45 degres (le reste du routage est deja en 45 degres).
- DRC : meme etat qu'avant (14 isolations, 10 bord de cuivre, 1 percage, 1 via isole), 0 element non relie, 0 ecart de parite.

Pas fait : deplacement de blocs sous le Nucleo (essai annule, le routeur laissait des courts-circuits), reduction generale des vias, re-routage complet. Les longs trajets herites du routage d'origine (par exemple RF_J1 vers U8) sont inchanges.

## 6. Retrace des couches 3 et 4 (10 novembre 2026, apres-midi)

Sauvegardes : `archives/avant_replan_couches34_20261110/`, `archives/avant_zones_couches34_20261110/`, `archives/avant_retrace2_couches34_20261110/`.

- Seules les zones sont retracees ; aucune piste, aucun via, aucun composant n'est modifie.
- Couche 4 : plan GND plein sur toute la carte.
- Couche 3 : 3 zones +5 V rectangulaires (gauche avec decrochement, bas au centre, milieu droite) ; +3,3 V sur le reste ; chaque via +5 V ou +3,3 V qui tombe dans l'autre zone a son propre ilot carre (pas de doigts, pas de liaisons ajoutees).
- DRC : 0 non relie, 0 ecart de parite, autres defauts identiques a l'etat avant retrace.
- Images vectorielles des 4 couches (SVG dans le deck, PDF dans `docs/presentation/pcb_layers/`).

## 7. Regle haute tension etendue a la charge fictive (10 novembre 2026)

Sauvegarde avant : `archives/avant_regle_dum_20261110/` (carte et regle).

- La regle `HV_1p25` (1,25 mm) ne couvrait pas les nets de la charge fictive ajoutee plus tard (`DUM_LOAD`, `DUM_G`, `DUM_SRC`, `DUM_VH`, sortie du pilote U99). Ils sont maintenant dans la regle ; l'exception des broches BNC (0,9 mm) couvre aussi J23.
- Les plans ont ete remplis a nouveau : ils s'eloignent de 1,25 mm de ces nets. Aucune piste, aucun via, aucun composant n'a bouge.
- DRC : 0 non relie, 0 ecart de parite ; 5 ecarts haute tension restent (0,86 a 1,24 mm au lieu de 1,25 mm) autour de la charge fictive : piste DUM_VH (couche 2) pres de deux vias (260,1 ; 86,5) et (263,1 ; 86,5), piste DUM_G pres d'une pastille de fixation de J23, piste DUM_LOAD pres de la broche GND de J23.
- Gerber, perçage, fichier de pose, DRC et PDF des couches regeneres dans `fabrication_PCBUniverse_20261110/`.

## 8. Correction des 5 ecarts haute tension de la charge fictive (10 novembre 2026)

Sauvegarde avant : `archives/avant_5_ecarts_hv_20261110/`. Captures avant / apres : `docs/presentation/captures_hv_20261110/`.

- Ecarts 1 et 2 (piste DUM_VH en couche 2 trop pres de deux vias) : le via +3,3 V de la broche 1 de U99 est decale de 1,2 mm vers la gauche (260,095 vers 258,9 ; 86,475) avec une piste F.Cu de 0,3 mm ; le via GND (263,105 ; 86,475) est supprime et la broche 4 est reliee au via voisin (263,484 ; 87,324) par une piste F.Cu de 0,3 mm.
- Ecarts 3 et 4 (piste DUM_G trop pres de la pastille de fixation de J23) : la diagonale est decalee de 0,13 mm (points (261,365 ; 80,635) et (262,825 ; 79,175)), la partie horizontale commence en (262,825 ; 79,175).
- Ecart 5 (DUM_LOAD pres de la broche GND de J23) : les 3 segments de DUM_LOAD passent de 1,0 mm a 0,9 mm (comme RF_AMP_IN).
- DRC : 0 ecart haute tension, 0 non relie, 0 ecart de parite ; aucun autre defaut nouveau.

## 9. Defauts restants corriges (10 novembre 2026, soir)

Sauvegarde avant : `archives/avant_corrections_diverses_20261110/` (carte, regles, projet, 8 feuilles).

- U77 (MSOP-10) et U79 (VSSOP-8) : largeur des pastilles 0,35 vers 0,30 mm (ecart 0,15 vers 0,20 mm).
- U17 : trou de la pastille centrale 0,2 vers 0,3 mm, pastille 0,5 vers 0,6 mm.
- Via +5 V en double (134,79 ; 62,75) supprime. Bout de piste Blanking de 1,39 mm et piste PWR5_OK de 0,015 mm supprimes.
- J1 / J2 (SMA bord de carte) : regle `SMA_edge_launch_J1_J2` dans `board_safety.kicad_dru` (cuivre au bord autorise).
- Serigraphie : 31 reperes deplaces (8 en texte reduit) : plus aucun chevauchement serigraphie / serigraphie ou serigraphie / cuivre.
- `lib_footprint_mismatch` mis a « ignore » dans `board_safety.kicad_pro` (U77, U79, U17 modifies volontairement).
- Blocs titre ajoutes aux 8 feuilles (titre, date 2026-11-10, rev A).
- Resultat : DRC 0 violation, 0 non relie, 0 ecart de parite ; ERC : 3 avertissements `endpoint_off_grid` et 3 `ground_pin_not_ground` (masses isolees GNDISO, voulu).

## 10. Fin des corrections (10 novembre 2026, nuit)

- ERC : les 3 avertissements `endpoint_off_grid` sont corriges (C191, C193 dans `detection_rapide.kicad_sch`, C192 dans `interverrouillage.kicad_sch` : composants et leurs etiquettes recales sur la grille). Sauvegarde : `archives/avant_alignement_erc_20261110/`. Restent 3 avertissements `ground_pin_not_ground` (masses isolees GNDISO de U86, U89, U99) : voulus.
- DRC apres recalage : 0 violation, 0 non relie, 0 ecart de parite (le recalage ne change aucun net).
- BOM : toutes les references fabricant verifiees en ligne le 10/11 (hors 5 lignes corrigees). Zeners : famille Vishay BZT52C-G3-08 (la famille Diodes BZT52C a un avis de fin de vie).
- Gerber relus avec gerbonara : 10 couches, contour 248,05 x 109,54 mm, 926 trous metallises et 7 non metallises, rendu cuivre/serigraphie coherent.
