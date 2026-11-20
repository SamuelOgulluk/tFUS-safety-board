# Acquisition — revision active du 30 octobre 2026

Le MCP3208 U28 conserve ses huit entrees, la reference U30 et les buffers U29. Voir [l architecture active](architecture_stm32_average_20261030.md).

- CH0 : RMS J1 conditionne (Analog1).
- CH1 : RMS J2 conditionne (Analog2).
- CH2 : seuil RF J1 haut reel (V_OV_HI).
- CH3 : seuil RF J1 bas reel (V_OV_LO).
- CH4 : seuil RF J2 haut reel (V_OV2_HI).
- CH5 : seuil RF J2 bas reel (V_OV2_LO).
- CH6 : rail +5 V divise par deux.
- CH7 : rail +3.3 V divise par deux.

Les sorties Analog1_MCU et Analog2_MCU vers J5/2 et J5/4 restent presentes. Ce sont des observations des memes detecteurs, pas deux mesures de securite independantes.

Les quatre chemins supplementaires R120/R121/R66/R67 et C124/C125/C93/C94 sont retires. Les seuils se lisent par CH2..CH5 ; J5/13, J5/15 et J16/3..4 sont desormais non connectes. J5/17 et J5/18 etaient deja inutilises dans la revision precedente.

## Filtres conserves

R40/R41 = 100 ohms ; C66/C67 = 1 nF : RC nominal seul de 100 ns. R42..R47 = 1 kohm ; C68..C73 = 100 nF : RC nominal seul de 100 us. Ces chiffres ne representent pas le temps d etablissement de la chaine complete : ils ne comprennent ni les detecteurs, ni les buffers, ni l impedance de source et les interactions avec les seuils. Les valeurs sont inchangees par la simplification.

Le SPI partage et les retours GATE_IN_MON / GATE_OUT_MON via U31 sont conserves. Une lecture MCP3208 avec ses propres chip-selects ne modifie pas les DAC et ne desarme pas la carte. Une transaction sur un DAC ou une baisse de CONFIG_VALID efface en revanche ARMED et impose ensuite un appui sur SW2.

Les anciens modules firmware et leurs descriptions sont historiques ; leur integration et leur mise a jour devront tenir compte de ces affectations. Aucun firmware n est modifie, compile ou flashe dans cette revision. Les mesures physiques en watts et la reponse impulsionnelle demandent toujours un etalonnage de la chaine reelle.

La surveillance moyenne est à implémenter dans le futur firmware ; J16/1 est maintenant non connecté et les DAC de moyenne sont retirés.

## Équations pour le futur firmware

Les relations entre J1, VRMS_J1_RAW, Analog1 et les codes ADC, avec les coefficients à calibrer et les limites pour les tirs de 50 µs, sont conservées dans [la note de transfert RMS pour le STM32](transfert_rms_pour_firmware_stm32.md).
