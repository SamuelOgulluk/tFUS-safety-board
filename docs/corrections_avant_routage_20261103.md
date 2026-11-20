# Corrections du 3 novembre 2026 — schémas et préparation du routage

Cette note remplace les constats antérieurs pour les modifications décrites ici. Aucun flash, aucune mise sous tension et aucun essai acoustique n’ont été effectués. Les schémas sont modifiés ; ce document ne constitue pas une autorisation de fabrication pour usage médical.

## Modifications appliquées

- S11 supprimé : J17 et R104 retirés ; entrée 6 de U74 fixée au +3,3 V. Aucun contrôle réel de calibration n’est perdu : ce contact n’en effectuait pas.
- I04 supprimé : U5, D2 et J8 retirés. Q1 ne commande plus que U4.
- I05 supprimé : J3 retiré. La communication PC par ST-LINK/USART2 est conservée.
- I03 conservé à la demande de l’utilisateur : U4, D1, J13 et R39 restent identiques.
- J20 ajouté sur la feuille de sécurité : connecteur 1×10 au pas de 2,54 mm. Broches 1 à 8 : PWR5_OK, HW_SUPPLY_OK, WD_OK, GAIN_J1_OK, GAIN_J2_OK, OV_OK, CONFIG_OK, CLEAR_N. Broches 9/10 : GND. Sonde haute impédance uniquement ; ces réseaux ne sont pas des sorties de puissance.
- R146 = 487 Ω, R147 = 1 kΩ, R148 = 536 Ω, R149 = 1 kΩ, tolérance initiale 0,1 %. R146 possède maintenant une référence d’achat correspondant effectivement à 487 Ω.
- R138/R139 gardent 30,9 kΩ/10,2 kΩ ; leurs références sont précisées pour des résistances 0,1 % / 10 ppm/K. La dérive totale doit rester dans l’enveloppe qualifiée.
- U13/U14/U33 et leur découplage passent au +5 V. Leurs six sorties alimentent exclusivement U76, dont les entrées acceptent 5 V ; ses sorties restent à 3,3 V. Cela retire le conflit de rails lors d’une saturation de l’OPA810.
- D61/D62 supprimées. U83/U84/U85 TPS259630DDAR interrompent respectivement la distribution du 6,5 V, du 5 V et du 3,3 V en surtension et limitent le courant. Le retour de U7 reste sur +5V_RAW, avant U84. FLT rejoint STOP_N via des sorties à drain ouvert.
- Les trois protections sont regroupées en colonne sur la feuille principale passée en A3. Les composants préexistants conservent leurs positions. Les empreintes nouvelles sont garées séparément sur le PCB de test ; les empreintes conservées n’ont pas été déplacées.
- Annotations d’alimentation en double corrigées. Empreintes U18/U44/U45 synchronisées en WSON avec pad thermique 7 à GND. Champs, polarités des condensateurs et noms de nets synchronisés entre schéma et PCB.

## Dimensionnement et marges

Les calculs distinguent tolérance initiale et dérive totale en fonctionnement. Avec 0,1 % initial, le seuil UV 5 V est proche de 4,763–4,856 V. Avec l’enveloppe totale 0,35 % par résistance et le courant de SENSE, la borne calculée devient 4,754–4,864 V. L’enveloppe totale inclut TCR et vieillissement ; elle ne découle pas de la seule inscription « 0,1 % ».

Pour R138/R139 à erreur totale ≤0,2 %, en cumulant les bornes du TPS7A26, les résistances, la ligne, la charge, le courant FB et la chute de U84 à 250 mA, le minimum statique calculé est proche de 4,869 V. La marge basse est donc étroite : les transitoires et les températures doivent être mesurés. Le délai du superviseur et les constantes RC empêchent de déduire de cette seule marge statique que la mesure reste spécifiée pendant une chute rapide.

U83 : OVLO nominal 7,188 V ; courant nominal ≈0,452 A. U84 : 5,280 V ; ≈0,400 A. U85 : 3,660 V ; ≈0,126 A. Les limites de surtension des eFuses servent à interrompre une panne ; elles ne remplacent pas les seuils plus serrés nécessaires au fonctionnement spécifié. R165 à R173 sont à 0,1 % ; les bornes constructeur et la dérive doivent être incluses à la qualification.

Chaque protection utilise un condensateur dV/dt de 33 nF et une réserve de 47 µF / 16 V. C168/C170/C172 : Panasonic EEU-FC1C470, polarisé, diamètre 5 mm, hauteur 11 mm, entraxe 2 mm. Les temps d’ouverture annoncés pour les protections sont typiques, pas des bornes garanties de toute la carte. Le modèle fonctionnel ne qualifie ni les pointes de tension, ni la limitation transitoire, ni la dissipation en défaut.

Budget de conception retenu : rail 5 V ≤250 mA en régime établi, rail logique ≤50 mA ; courants réels à mesurer. Avec environ 0,31 A sur le 6,5 V, U80 de 0,5 A conserve de la marge en régime établi. À 250 mA, U7 dissipe environ 0,38 W ; à 50 mA, U1 environ 0,16 W hors courant de repos. Le cuivre, les pads thermiques et les séquences d’appel de courant doivent être pris en compte au placement. Aucun minimum de cuivre ne doit être validé par ces seuls chiffres.

## Interfaces et domaine RF

La spécification parallèle Tomco T002968 issue K indique un pull-down GATE interne de 10 kΩ, commun au connecteur coaxial et à la broche 20 du DB25. Avec R37 = 10 kΩ, la charge résistive est proche de 5 kΩ ; R35 = 33 Ω n’est pas une terminaison RF de 50 Ω. Le courant haut est voisin de 1 mA. La longueur du câble et les fronts restent à vérifier. SHUTDOWN (broche 19) possède un pull-up interne de 10 kΩ ; R39 = 1 kΩ impose le niveau bas quand U4 est ouvert ou J19 coupé. Ne pas utiliser l’entrée PTT en parallèle pour contourner la GATE.

Nucleo : J14/5 correspond à CN7/6 E5V. Utiliser JP5 dans la position E5V, garder le ST-LINK alimenté pour son MCO et l’USB série, et vérifier la révision exacte MB1136. Les essais doivent couvrir USB seul, 12 V seul, les deux ordres de branchement et la perte de chaque rail. Les 24 routes du pinmap sont conservées. Aucun nouveau firmware n’a été flashé.

À 100 W / 50 Ω, la ligne principale vaut 70,71 V RMS. Pour un prélèvement idéal −40 dB chargé correctement, on obtient 0,707 V RMS, soit 1 V crête. La gamme rapide basse donne environ ±0,801 V autour de 1,25 V, donc reste dans les rails. La gamme sensible n’est pas destinée à rester linéaire à 100 W.

Les capacités de filtre existantes sont conservées : FLT2 ≈84,6 kHz, FLT3 ≈77,6 kHz et FLT4 ≈18,1 kHz. La constante nominale de FLT4 est ≈8,8 µs ; cela ne démontre pas la fidélité de l’énergie d’un pulse de 50 µs. Les ADC mesurent l’enveloppe RMS, pas la porteuse. Le rapport des ponts RMS reste 0,80032 ; le MCP3208 de référence 3 V sature vers 3,7485 V RMS brut.

La résistance 75 Ω suit la recommandation ADL5511. Une approximation résistive 75 Ω || 250 Ω || 12,49 kΩ donne 57,43 Ω : la véritable adaptation à 517 kHz et les gains doivent être mesurés. Base de calcul : couplage −40 dB, aucun atténuateur supplémentaire. Le C10067-13 Werlatone reste un candidat à confirmer par la fiche de la variante commandée et les données de l’exemplaire. Le Pulsar C40-112-481/5N est spécifié 200 W seulement pour un ROS meilleur que 1,2 ; ne pas extrapoler cette tenue à un transducteur désadapté. La directivité de 20 dB ne permet pas de garantir une mesure de très faible réflexion devant 100 W incidents.

## Vérifications effectuées et limites

- ERC configuré : zéro violation ; zéro conflit de parité schéma/PCB après synchronisation.
- 324 composants ; correspondance des broches connectées et des pads des empreintes contrôlée. Cette vérification ne remplace pas les plans cotés de chaque connecteur, leur sens de montage et l’encombrement du boîtier.
- Conservation des positions des composants préexistants et de I03 vérifiée. PCB toujours non routé ; les défauts géométriques et les liaisons non routées du placement de test ne sont pas une validation de fabrication.
- Onze régressions LTspice de logique passent avec les charges Tomco documentées : configuration, dépassement J1/J2, gain J1/J2, ligne ACT forcée, watchdog, signal sous seuil, 100 W dans la gamme basse et deux canaux d’arrêt d’urgence.
- Pour ces onze tests, les eFuses sont explicitement contournées par un modèle de liaison : cela vérifie la logique sous rails établis, pas les protections d’alimentation. Le modèle complet d’eFuse rencontre un problème de convergence au démarrage ; aucun PASS n’est revendiqué pour ce modèle.
- Les tests C historiques du firmware ne sont pas remplacés par ces essais SPICE. Aucune mesure de temps réel sur STM32 n’a été effectuée.

Restent à mesurer sur prototype ou montage d’évaluation : démarrage à charge maximale, coupures et surtensions sur chaque rail, absence de réalimentation par USB/GPIO/VREF, température des régulateurs et eFuses, fronts GATE sur le câble réel, précision RMS et énergie des salves 50 µs, calibration des seuils et du coupleur, latence complète jusqu’à l’extinction du Tomco. Les courbes de protection typiques et les hypothèses de modèles ne constituent pas une preuve de panne unique sûre. Le défaut interne d’une référence analogique et les erreurs acoustiques ne sont pas intégralement couverts par les nouvelles protections des rails.

La qualification acoustique Isppa/Ispta/MI est distincte de ces contrôles électriques. Le profil synthétique de firmware doit rester interdit pour les tirs de production.

## Sources et fichiers

- [TPS2596](https://www.ti.com/lit/ds/symlink/tps2596.pdf), [TPS7A26](https://www.ti.com/lit/ds/symlink/tps7a26.pdf), [TLV3502](https://www.ti.com/lit/ds/symlink/tlv3502.pdf), [SN74LVC32A](https://www.ti.com/lit/ds/symlink/sn74lvc32a.pdf).
- [ADL5511](https://www.analog.com/media/en/technical-documentation/data-sheets/adl5511.pdf), [interface Tomco](https://www.tomcorf.com/pdf/interface.pdf), [NUCLEO MB1136](https://www.st.com/resource/en/user_manual/dm00105823-nucleo-f401re-user-manual-stmicroelectronics.pdf).
- Calculs et contrôles : output/preroute_cleanup_20261103/verification.json et proposal/validation.json. Les deux fichiers distinguent les hypothèses initiales et les contrôles finaux.
- Sauvegarde initiale : archives/before_preroute_cleanup_20261103/ ; sauvegarde avant application des protections : archives/before_validated_power_apply_20261103/.
