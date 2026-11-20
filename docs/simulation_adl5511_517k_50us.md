# Essai LTspice à 517 kHz, tirs de 50 µs

[Rapport détaillé](../output/adl5511_517k_50us/RAPPORT.md) · [Courbes](../output/adl5511_517k_50us/tir_50us.png) · [Ouvrir dans LTspice](../simulation/ltspice/adl5511_517k_50us/essai_517k_50us.asc).

12 essais terminés, plus vérification du fichier graphique et de son circuit généré. Modèle comportemental carré/filtre/racine, non fabricant : aucune précision garantie de l’ADL5511 réel. FLT1/2/3 sont représentés séparément ; leur interaction avec l’algorithme RMS n’est pas validée. Aucun condensateur, schéma, PCB ou firmware modifié.

Dans le modèle, la moyenne sur les 5 dernières microsecondes du tir présente environ −0,4 % d’erreur après calibration continue simulée. L’intégration du signal RMS calibré au carré limitée aux 50 µs récupère environ 80,6 % de l’énergie : la décroissance après tir doit être prise en compte. La fidélité physique et le calendrier de l’ADC/STM32 restent à caractériser.
