> Revision active du 29 octobre 2026 : [architecture simplifiee](architecture_simplifiee_20261029.md), 356 composants, 43 circuits integres. Une seule memoire ARMED, rearmement au bouton ; les anciennes commandes Reset/ARM et relectures paralleles ne s appliquent plus. Les sections datees ci-dessous sont historiques.

# Câblage proposé du bloc de détection rapide

**État actuel :** voir [commande_stm32_tomco.md](commande_stm32_tomco.md). Les seuils sont désormais produits par un DAC SPI, le centre RF est 1,25 V, le 555 est remplacé et les coupures GATE/SHUTDOWN sont câblées. Les sections suivantes conservent l'historique des étapes antérieures.

## Mise à jour du 16 octobre 2026

L'entrée rapide est désormais intégrée à J1 : C40/R11/R12 alimentent U12, et R13/R14/C41/C42 produisent la polarisation. J12 est retiré. Le détail actuel, les valeurs et les limites sont dans [integration_entree_rapide_J1.md](integration_entree_rapide_J1.md). Les sections ci-dessous décrivent l'étape antérieure ; leurs indications concernant une source indépendante et J12 sont remplacées par cette intégration. Les quatre seuils et la coupure autonome restent à concevoir.

## État du live après câblage du 15 octobre 2026

Le fichier modifié est **`board_safety/board_safety.kicad_sch`**, ouvert dans KiCad. Le contrôle de l'interface avait révélé que la fenêtre initiale affichait le fichier de `backup_SAR` ; après clarification de l'utilisateur, les modifications ont été reportées sur le live en préservant ses objets existants. Un instantané du live avant intervention est conservé dans `tmp/board_safety_before_rapid_wiring.kicad_sch`.

- U12 : OPA810 suiveur, +5 V/GND, découplage C32, entrée RF_SENSE_BIASED et sortie RF_BUF.
- R10 : 47 ohms, valeur de départ pour tester l'isolation de la charge capacitive ; RF_BUF -> RF_CMP.
- U13 : TLV3502, surtension positive/négative ; U14 : TLV3502, présence positive/négative ; alimentation 3,3 V, C34/C33 de 100 nF.
- U15/U16 : SN74LVC1G32DBVR, deux OU logiques distincts ; OV_TRIP et RF_EVENTS. Symboles standards 74xGxx intégrés au schéma, sans nouvelle bibliothèque à installer.
- C35/C36/C37 : 1 microfarad de réserve locale ; C38/C39 : 100 nF pour les OU.
- J12 : connecteur d'essai 6 broches, RF_SENSE_BIASED, V_OV_HI, V_OV_LO, V_DET_HI, V_DET_LO, GND. Il attend un conditionnement et des seuils externes ; aucune entrée ne reçoit directement le coaxial de puissance.
- J5/25 : RF_EVENTS vers PA8 ; J5/29 : OV_TRIP vers PC2. Le faisceau physique doit suivre ces nouvelles affectations.
- EP U8/U9 reliées à GND ; alimentation VPOS U8 reconnectée au +5 V ; trois broches inutilisées J9 marquées non connectées.
- Feuille agrandie au format A3 pour présenter le bloc rapide séparément en bas.

Contrôles : chargement/export de la connectivité par KiCad, vérification de 27 affectations de nets dont alimentations, buffer, comparateurs, OU, J5 et EP. Zéro divergence sur ces vérifications. Le court-circuit RF_BUF/GND survenu pendant l'édition a été corrigé. Le contrôle électrique final n'indique aucune broche non connectée mais reste non vierge : 26 signalements (21 conflits de types de broches, 2 alimentations non déclarées comme pilotées, 2 étiquettes pendantes, 1 nom partagé local/global). Ce résultat ne valide pas le schéma complet.

**Non réalisés :** prélèvement RF de puissance, génération des quatre seuils, preuve de stabilité du buffer, hystérésis supplémentaire éventuelle, mémoire de défaut prioritaire et temporisation autonome de coupure. OV_TRIP est une télémétrie, pas encore une inhibition matérielle. Le connecteur J12 rend ces interfaces explicites pour le banc ; il ne remplace pas ces fonctions. Pas de validation de sécurité ni de fabrication autorisée par ce seul câblage.

Le guide initial ci-dessous utilisait U10/U11 pour les comparateurs. Dans le live câblé, les repères effectifs sont **U13/U14** ; U12 reste l'OPA810. Les descriptions de principe doivent se lire avec cette correspondance.

## Limite du présent bloc

Le bloc proposé détecte des dépassements et des événements RF. Il ne mesure pas numériquement une crête et ne constitue pas encore une protection complète. Restent à dimensionner : prélèvement tension RF compensé/protégé, niveaux des seuils, hystérésis et maintien de défaut/temporisation. Ne pas laisser les entrées de seuil flottantes à la mise sous tension.

Les prises J1/J2 et les sorties VRMS lentes des ADL5511 ne sont pas utilisées comme source directe de ce nouveau bloc. La tension au transducteur inclut les ondes incidente et réfléchie. Le signal `RF_SENSE_BIASED` ci-dessous est une interface à concevoir depuis un prélèvement au plan de référence du transducteur, avec atténuation, protection et décalage continu. Ce n'est pas un nouveau nom à poser directement sur le conducteur RF de puissance.

## Signal d'entrée et alimentation

- U12 = OPA810ID/IDR, SOIC-8 : buffer suiveur, alimentation +5 V/GND.
- U10 = TLV3502AIDR, SOIC-8 : fenêtre de surtension, alimentation +3,3 V/GND.
- U11 = TLV3502AIDR, SOIC-8 : fenêtre de présence RF, alimentation +3,3 V/GND.
- Le signal conditionné est centré sur une référence `VBIAS` nominalement 1,65 V. Atténuation et marges doivent garder le signal dans la plage commune exploitable par le buffer et les comparateurs, sans saturation. La précision et le bruit de VBIAS et des seuils font partie du dimensionnement.

## U12 : OPA810 en suiveur

- 7, VS+ : +5 V.
- 4, VS- : GND.
- 3, IN+ : `RF_SENSE_BIASED`.
- 2, IN- : relier directement à 6, OUT.
- 6, OUT : net `RF_BUF`, contre-réaction prise ici.
- 1, 5, 8 : non connectées.
- Ajouter 100 nF entre 7 et 4, au plus près, et 1 microfarad de réserve locale.

L'amplificateur doit attaquer quatre entrées et leurs pistes. TI demande d'étudier l'isolation des charges capacitives au-delà de 10 pF. Prévoir une empreinte de résistance série entre RF_BUF et le net distribué `RF_CMP`, avec la contre-réaction avant cette résistance. La valeur reste à choisir selon la charge et la stabilité mesurées ; ne pas imposer un gros condensateur sur ce noeud rapide.

## U10 : deux comparaisons de surtension

- 8 : +3,3 V ; 5 : GND.
- 1, +IN A : RF_CMP.
- 2, -IN A : `V_OV_HI`.
- 7, OUT A : `OV_POS` ; haut lorsque RF_CMP dépasse V_OV_HI.
- 3, +IN B : `V_OV_LO`.
- 4, -IN B : RF_CMP.
- 6, OUT B : `OV_NEG` ; haut lorsque RF_CMP passe sous V_OV_LO.
- Ajouter 100 nF entre 8 et 5 et 1 microfarad de réserve locale.

## U11 : présence RF au-dessus du seuil de détection

- 8 : +3,3 V ; 5 : GND.
- 1, +IN A : RF_CMP.
- 2, -IN A : `V_DET_HI`.
- 7, OUT A : `RF_POS`.
- 3, +IN B : `V_DET_LO`.
- 4, -IN B : RF_CMP.
- 6, OUT B : `RF_NEG`.
- Ajouter 100 nF entre 8 et 5 et 1 microfarad de réserve locale.

Ordre des seuils visé : V_OV_LO < V_DET_LO < VBIAS < V_DET_HI < V_OV_HI. Ce sont des seuils à générer et à dimensionner ; aucune valeur de sécurité n'est fixée. Pour des seuils symétriques, leurs écarts à VBIAS représentent les amplitudes de détection et de surtension après atténuation. Le comportement lors de la mise en route des références doit maintenir l'autorisation RF inhibée.

## Traitement des sorties

Les quatre sorties sont push-pull : **ne jamais les relier ensemble**.

- Une porte OU logique 3,3 V reçoit OV_POS et OV_NEG ; sa sortie `OV_TRIP` doit alimenter une mémoire de défaut matérielle prioritaire sur l'autorisation RF. Cette mémoire et son raccordement à la logique existante restent à concevoir. Ne pas relier directement OV_TRIP au signal Out du MCU : ce serait une connexion de deux sorties.
- Une seconde porte OU reçoit RF_POS et RF_NEG ; sa sortie `RF_EVENTS` est une suite d'événements RF, pas une enveloppe continue. Proposition de liaison de diagnostic : J5/25 vers PA8/TIM1_CH1 de la Nucleo, selon le brochage J5 documenté.
- Une copie logique de OV_TRIP peut être dirigée sur J5/29, PC2, pour journalisation, en complément du chemin matériel.
- Retirer les marques de non-connexion sur J5/25 et J5/29 si ces raccordements sont effectués, et réaliser les fils correspondants dans le faisceau Nucleo.

Au repos RF_EVENTS peut rester bas ; pendant la RF, il peut revenir bas autour de chaque passage par zéro. Il faut donc une logique de suivi et de temporisation de présence, tenant compte de la fréquence, du seuil et de la fin réelle des tirs. À 200 kHz, la période est 5 microsecondes : le délai de reconnaissance d'absence ne peut pas être promis égal à une microseconde pour toute phase et toute amplitude. La limite de durée critique doit être imposée matériellement si elle fait partie de la protection autonome.

## Sources

Correction du 15 octobre : la capture utilisateur montre un symbole importé nommé TLV3502AIDR mais avec le brochage du TLV3501 (SHDN 8, V+ 7, V- 4, NC 1/5). Ne pas l'utiliser pour le composant TLV3502. La bibliothèque locale `board_safety/RF_Verified.kicad_sym`, déclarée dans la table du projet, fournit `RF_Verified:TLV3502AIDR` avec les huit broches du double comparateur. Chargement et export SVG vérifiés avec KiCad CLI. L'utilisateur doit remplacer les symboles U10/U11 et refaire leurs fils ; le schéma principal n'a pas été modifié automatiquement.

- [TI TLV3502](https://www.ti.com/lit/ds/symlink/tlv3502.pdf), page 3 : brochage D/DCN. Attention, ce brochage n'est pas celui d'un double ampli opérationnel standard.
- [TI OPA810](https://www.ti.com/lit/ds/symlink/opa810.pdf), page 3 : brochage SOIC-8 ; section charge capacitive : étude de la résistance d'isolation de sortie.
- `docs/choix_stm32_interface_j5.md` : affectation proposée du faisceau Nucleo. Les sources et seuils restant inconnus sont explicitement représentés comme interfaces, pas comme circuits achevés.
