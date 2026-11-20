# Proposition de prelevement RF — 29 octobre 2026

Statut : candidat dimensionne, non commande, schemas non modifies. La demande principale de correction et de redondance reste a implementer et verifier.

Base retrouvee dans docs/brief_initial_original.txt : Tomco BT00100-AlphaS-CW, ligne 50 ohms, porteuse 200 kHz–2 MHz. Dimensionnement nominal propose : 1–100 W ; 200 W est un point de calcul supplementaire, pas une puissance autorisee pour le Tomco ou une limite clinique.

## Ensemble propose

- Werlatone C10067-13 : double coupleur, ligne principale N femelle, sorties incident/reflechi BNC. 0,01–30 MHz, 500 W CW, couplage 40 +/-1 dB, directivite >=20 dB, perte insertion <=0,25 dB. Fourniture directe fabricant, prix sur devis non invente.
- Deux Mini-Circuits HAT-6A+, un par sortie prelevee : 6 dB nominaux, 50 ohms, DC–2 GHz, BNC male/femelle, puissance 1,6 W a 25 degC avec derating. Cables BNC vers SMA adaptes aux prises de la carte.
- Les attenuateurs sont sur les PRELEVEMENTS, jamais sur la ligne de puissance.

Sources consultees le 29 octobre 2026 :
https://werlatone.com/product/C10067/datasheet
https://www.minicircuits.com/pdfs/HAT-6A%2B.pdf
https://www.minicircuits.com/WebStore/dashboard.html?model=HAT-6A%2B
https://www.digikey.com/en/products/detail/mini-circuits/HAT-6A/19186386

## Calculs nominaux, ports charges en 50 ohms

Attenuation nominale totale 46 dB ; Psample=Pline*10^(-4,6). Pour un sinus : Vrms=sqrt(50*Psample), Vcrete=sqrt(2)*Vrms.

- 1 W : 0.0251189 mW ; 0.0354393 V RMS ; 0.0501187 V crete sinus.
- 10 W : 0.251189 mW ; 0.112069 V RMS ; 0.158489 V crete sinus.
- 100 W : 2.51189 mW ; 0.354393 V RMS ; 0.501187 V crete sinus.
- 200 W : 5.02377 mW ; 0.501187 V RMS ; 0.708786 V crete sinus.

Ces tensions sont des equivalents 50 ohms, pas une prediction sur la carte actuelle. R6/R7=75 ohms, l'impedance des detecteurs et les nouvelles branches redondantes imposent un recalcul de charge et une calibration. Ne pas brancher deux terminaisons completes en parallele pour ajouter la redondance.

## Consequences pour les corrections en attente

Le couplage ne corrige pas l'offset de l'AD734. Il faut dimensionner le gain avant mise au carre, la correction de zero et le budget d'erreur thermique des deux voies. Les limites moyennes devront se rapporter au zero calibre et a la sous-estimation maximale caracterisee.

Le pont RF rapide actuel proche de 1/2 ne convient pas au passage de 100 W avec cet ensemble : 0,501 V crete preleve donne environ 0,251 V autour de VBIAS, au-dessus de la marge haute maximale actuelle d'environ 0,137 V. Un rapport proche de 1/5 est un candidat (8,87 kohms / 2,2 kohms), a simuler avec l'impedance et les capacites reelles avant application. Ne pas reutiliser les anciens codes DAC en watts.

La redondance approuvee doit porter sur deux detecteurs RMS J1, deux multiplieurs, deux filtres et deux comparaisons, avec arret si UNE voie depasse son seuil. Les references, alimentations et le prelevement commun restent des causes communes a analyser ; cela ne constitue pas une tolerance a toute panne unique.

## Points qui empechent une qualification finale

La fiche C10067 ne garantit pas explicitement pour cette reference la tenue a reflection totale : la mention generale « many ... Mismatch Tolerant » n'est pas une garantie individuelle. Obtenir confirmation fabricant a charge ouverte/court-circuitee et pour les puissances directe/inverse prevues avant achat.

La directivite 20 dB limite la mesure de faibles reflexions ; une onde de fuite peut equivaloir a environ 1 % de la puissance incidente et interferer avec l'onde reflechie. Ce n'est pas une precision garantie a 1 %.

La tolerance 6 +/-0,3 dB du HAT-6A+ est referencee a 10 MHz ; la couverture DC–2 GHz ne garantit pas a elle seule cette precision a 200 kHz. Caracteriser l'ensemble aux frequences utilisees. Les tolerances, temperature et desadaptation ne sont pas comprises dans les calculs nominaux ci-dessus.
