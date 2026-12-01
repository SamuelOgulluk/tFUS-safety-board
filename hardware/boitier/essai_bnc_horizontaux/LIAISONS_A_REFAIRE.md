# Liaisons à refaire après le passage des BNC en horizontal (J6, J7, J22, J24)

Les nouveaux BNC (TE 1478035, empreinte `BNC_TEConnectivity_1478035_Horizontal`) sont posés sur le bord de la carte : J6, J7 et J22 sur le bord nord, J24 sur le bord ouest. Pour qu'ils tiennent, j'ai retiré uniquement les morceaux de pistes qui touchaient leurs pastilles. Il reste **16 liaisons non connectées** (lignes de chevelu dans KiCad) ; tout le reste de ton routage est intact.

Largeurs d'origine : TXgateIn / TXgateOut 0,5 mm ; Net-(D4-A1) (J22, haute tension) 0,8 à 1,5 mm sur In1 ; MRI_SIG / MRI_GND 0,3 mm ; V_OV_HI / V_OV_LO 0,3 à 0,5 mm ; Blanking 0,3 à 0,4 mm ; GATE_IN_MON 0,25 à 0,3 mm ; SPI2_MOSI 0,25 mm ; PA_PWR_REQ 0,5 mm ; GAIN_J2_REQ 0,3 mm. Règles à respecter : 1,25 mm autour du réseau Net-(D4-A1) (règle HV_1p25) et 1,0 mm autour de MRI_SIG / MRI_GND (règle MRI_isolation).

| Réseau | De | (x ; y) mm | À | (x ; y) mm |
|---|---|---|---|---|
| Blanking | Piste [Blanking] sur F.Cu, long. 26,8597 mm | 245.5 ; 50.5 | Piste [Blanking] sur F.Cu, long. 3,9244 mm | 187.2 ; 28.2 |
| Blanking | Piste [Blanking] sur In1.Cu, long. 1,2445 mm | 182.6 ; 39.0 | Piste [Blanking] sur In1.Cu, long. 9,3200 mm | 163.8 ; 42.9 |
| GAIN_J2_REQ | Piste [GAIN_J2_REQ] sur F.Cu, long. 3,2205 mm | 32.7 ; 115.8 | Piste [GAIN_J2_REQ] sur F.Cu, long. 10,8535 mm | 45.8 ; 128.9 |
| GATE_IN_MON | Piste [GATE_IN_MON] sur In1.Cu, long. 0,3000 mm | 181.0 ; 26.0 | Piste [GATE_IN_MON] sur In1.Cu, long. 135,7000 mm | 165.7 ; 26.0 |
| GATE_IN_MON | Piste [GATE_IN_MON] sur In1.Cu, long. 2,2044 mm | 32.2 ; 117.0 | Piste [GATE_IN_MON] sur In1.Cu, long. 17,7226 mm | 55.5 ; 117.0 |
| MRI_GND | Piste [MRI_GND] sur In1.Cu, long. 2,6924 mm | 36.7 ; 125.8 | Pad métallisé 2 [MRI_GND] de J24 | 25.0 ; 129.0 |
| MRI_SIG | Pad métallisé 1 [MRI_SIG] de J24 | 30.0 ; 124.0 | Piste [MRI_SIG] sur In1.Cu, long. 2,1213 mm | 34.5 ; 122.5 |
| Net-(D4-A1) | Pad métallisé 1 [Net-(D4-A1)] de J22 | 219.5 ; 33.2 | Piste [Net-(D4-A1)] sur In1.Cu, long. 20,7350 mm | 219.5 ; 36.0 |
| PA_PWR_REQ | Piste [PA_PWR_REQ] sur In1.Cu, long. 3,3143 mm | 24.8 ; 124.8 | Piste [PA_PWR_REQ] sur In1.Cu, long. 4,8188 mm | 32.5 ; 132.5 |
| PA_PWR_REQ | Piste [PA_PWR_REQ] sur In1.Cu, long. 86,4000 mm | 22.5 ; 116.9 | Piste [PA_PWR_REQ] sur In1.Cu, long. 1,5000 mm | 22.5 ; 122.5 |
| SPI2_MOSI | Piste [SPI2_MOSI] sur In1.Cu, long. 2,5456 mm | 37.6 ; 95.0 | Piste [SPI2_MOSI] sur In1.Cu, long. 8,1317 mm | 46.5 ; 93.7 |
| TXgateIn | Pad métallisé 1 [TXgateIn] de J6 | 173.2 ; 33.2 | Piste [TXgateIn] sur F.Cu, long. 2,1600 mm | 173.2 ; 37.4 |
| TXgateIn | Piste [TXgateIn] sur F.Cu, long. 2,4575 mm | 183.3 ; 36.3 | Piste [TXgateIn] sur F.Cu, long. 1,5486 mm | 175.4 ; 37.4 |
| TXgateOut | Pad métallisé 1 [TXgateOut] de J7 | 201.3 ; 33.2 | Piste [TXgateOut] sur F.Cu, long. 2,0082 mm | 193.6 ; 38.0 |
| V_OV_HI | Piste [V_OV_HI] sur F.Cu, long. 5,0000 mm | 183.3 ; 57.4 | Piste [V_OV_HI] sur In1.Cu, long. 20,4594 mm | 142.9 ; 32.5 |
| V_OV_LO | Piste [V_OV_LO] sur F.Cu, long. 6,4900 mm | 112.1 ; 42.5 | Piste [V_OV_LO] sur F.Cu, long. 0,9750 mm | 105.2 ; 102.3 |

Les liaisons des signaux de bus (Blanking, V_OV_LO, V_OV_HI, GATE_IN_MON, SPI2_MOSI, PA_PWR_REQ, GAIN_J2_REQ) sont des coupures locales de canaux existants : il suffit de contourner les pastilles des nouveaux BNC.