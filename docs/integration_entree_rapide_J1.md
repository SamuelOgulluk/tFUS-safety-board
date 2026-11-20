# Entrée rapide intégrée à J1 — 16 octobre 2026

**23 octobre :** J2 dispose désormais de sa propre voie rapide de dépassement,
indépendante de sa branche RMS ; la présence RF reste surveillée sur J1.
Voir [protection_rapide_J2.md](protection_rapide_J2.md), qui remplace les
mentions ci-dessous indiquant que J2 n'est relié à aucune voie rapide.

**Mise à jour suivante :** [commande_stm32_tomco.md](commande_stm32_tomco.md) décrit les seuils SPI et la coupure Tomco. La polarisation ci-dessous à 1,65 V est remplacée par 1,25 V issue de la référence DAC ; les seuils ne sont plus flottants.

Fichier live : `board_safety/board_safety.kicad_sch`. Les placements que l'utilisateur avait modifiés dans KiCad ont été sauvegardés avant intervention. Aucun fichier du dossier `backup_SAR` n'a été modifié. Instantané de départ : `tmp/live_before_rf_integration_20261016.kicad_sch`.

## Chemin du signal

Le signal du coupleur entre sur J1/1, net `RF_J1`. Sa branche RMS existante reste J1 -> C18 -> U8/RFIN. Une nouvelle branche est raccordée au même point, avant C18 :

`RF_J1 -> C40 -> R11 -> RF_SENSE_BIASED -> U12/3`.

R12 relie RF_SENSE_BIASED à VBIAS_RF. U12 reste un suiveur avec sa contre-réaction prise avant R10. Le connecteur d'essai J12 et ses raccordements sont retirés. J2/1 est nommé RF_J2 et continue vers C20/U9 ; il n'est pas relié à la nouvelle voie rapide. Le sens incident/réfléchi dépend du câblage physique du coupleur : ce choix doit être identifié sur les câbles.

## Composants ajoutés

- C40 : 100 nF, non polarisé, X7R, au moins 25 V ; couplage AC de la branche rapide.
- R11/R12 : 2,2 kohms, 1 % ; atténuation AC nominale de moitié, charge approximative 4,4 kohms sur le prélèvement lorsque VBIAS_RF est découplée.
- R13/R14 : 10 kohms, 1 %, pont entre +3,3 V et GND. Point milieu VBIAS_RF, nominalement 1,65 V.
- C41 : 100 nF et C42 : 1 microfarad, non polarisés, au moins 10 V, en parallèle entre VBIAS_RF et GND. Empreintes ajoutées : R/C 0603.

La coupure du couplage C40 avec R11+R12 est approximativement 360 Hz, très inférieure à 200 kHz. Pour une sinusoïde +10 dBm dans une charge de 50 ohms, la tension est nominalement 1 V crête : le nouveau signal varie alors approximativement de 1,15 à 2,15 V. Cela suppose les niveaux annoncés au port du coupleur et une charge correctement caractérisée. Le rapport d'atténuation réel et la charge à l'entrée doivent être calibrés ; les courts tirs peuvent provoquer une excursion de ligne de base à leur début/fin.

La polarisation est issue du rail 3,3 V, sans référence de précision ni buffer dédié. R13||R14 et C41+C42 donnent une constante de temps d'environ 5,5 ms. Le démarrage doit être inhibé jusqu'à stabilisation. Ce montage ne comprend pas une protection contre une connexion accidentelle de la RF de puissance, ni un écrêtage de défaut validé.

## Corrections

R6/R7, 75 ohms, sont désormais reliées à GND côté bas. Le retour de C19/C21 est donc également à GND, et leurs autres bornes restent sur FLT1 de U8/U9. Les connexions attendues correspondent à la section de brochage de la fiche ADL5511. L'alimentation de U14 présentait un espace de 1,27 mm près de #PWR077 ; elle est reconnectée au +3,3 V.

## État restant

Les quatre références V_OV_HI, V_OV_LO, V_DET_HI et V_DET_LO ne sont pas encore générées. Le retrait de J12 rend cette absence explicite dans l'ERC : quatre entrées non pilotées et quatre avertissements d'étiquettes isolées. Ne pas mettre en fonctionnement le bloc avec ces entrées flottantes. Le circuit de seuils, le maintien de présence, le verrouillage de défaut et la coupure autonome restent à concevoir. Le bloc surveille un signal du coupleur ; il ne mesure pas la tension totale au transducteur.

Sources : [ADL5511](https://www.analog.com/media/en/technical-documentation/data-sheets/ADL5511.pdf), brochage et raccordement d'entrée ; [OPA810](https://www.ti.com/lit/ds/symlink/opa810.pdf), brochage, suiveur et charge capacitive. Les valeurs de conditionnement sont un dimensionnement de prototype, pas des seuils de sécurité validés.
