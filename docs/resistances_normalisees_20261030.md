# Résistances normalisées — 30 octobre 2026

Choix confirmé par l’utilisateur : valeurs normalisées achetées séparément, sans se limiter au coffret photographié. Ce coffret ne contient qu’une valeur E96 sur quatre et ses résistances sont à 1 % en 0805. Les empreintes et tolérances du schéma restent conservées, notamment 0,1 % en 0603 pour les quatre résistances modifiées. Aucun composant n’est ajouté.

Sur les 101 résistances, trois valeurs n’appartenaient pas aux séries E24/E96 : 30,3 kΩ, 493 Ω et 352 kΩ. Quatre repères sont mis à jour afin de conserver aussi le rapport du régulateur.

- R138 : 30,3 kΩ → 30,9 kΩ, 0,1 %, 0603. Exemple catalogué : YAGEO RT0603BRD0730K9L, documenté dans la [nomenclature de référence TI](https://www.ti.com/jp/lit/pdf/slvucf0).
- R139 : 10 kΩ → 10,2 kΩ, 0,1 %, 0603. Exemple : [YAGEO RT0603BRD0710K2L](https://www.yageogroup.com/component-documentation/download/specsheet/RT0603BRD0710K2L).
- R146 : 493 Ω → 499 Ω, 0,1 %, 0603. Exemple : [YAGEO RT0603BRD07499RL chez DigiKey](https://www.digikey.com/en/products/detail/yageo/RT0603BRD07499RL/5139118).
- R152 : 352 kΩ → 348 kΩ, 0,1 %, 0603. Exemple : YAGEO RT0603BRD07348KL, documenté dans la [nomenclature de référence TI](https://www.ti.com/jp/lit/pdf/tidrjg0).

Les références sont cataloguées ; les quantités disponibles et délais doivent être revérifiés au moment de la commande. Aucun prix ni stock en temps réel n’est garanti par cette note. Les autres résistances gardent leurs valeurs normalisées existantes ; l’inventaire complet est dans output/standard_resistors_20261030/resistances_normalisees.csv.

## Effets nominaux

Le [TPS7A26](https://www.ti.com/lit/ds/symlink/tps7a26.pdf) utilise VFB = 1,24 V : sa sortie passe de 4,99720 V à 4,99647 V, soit −0,73 mV. Le courant nominal dans le pont reste voisin de 122 µA.

Le [TPS3702AX33](https://www.ti.com/lit/ds/symlink/tps3702.pdf), SET haut, conserve son principe de seuil UV : la limite externe nominale passe de 4,82836 V à 4,84777 V. La coupure basse devient légèrement plus restrictive. L’autre borne de la fenêtre +5V reste à environ 5,170 V.

Le [TPS3700](https://www.ti.com/product/TPS3700) utilise un seuil nominal de 0,4 V : la limite haute +12V passe de 14,48 V à 14,32 V. La coupure haute devient légèrement plus restrictive ; la borne basse reste à 9,88 V.

Ces valeurs sont nominales et ne remplacent pas le budget de tolérances complet. Les résistances RF R6/R7 restent à 75 Ω ; cette normalisation ne modifie pas l’adaptation RF et ne constitue pas sa validation expérimentale.

## Vérifications

276 composants conservés ; toutes les connexions broche à broche, les empreintes et les tolérances sont identiques. Les 101 résistances appartiennent à E24 ou E96. L’ERC configuré reste à 62 anomalies préexistantes, sans anomalie nouvelle liée à cette modification. Les modèles LTspice historiques demeurent non valides pour l’architecture active. Le PCB expérimental et le firmware ne sont pas modifiés.

[Rapport machine](../archives/nettoyage_20261103/output/standard_resistors_20261030/verification.json) · [Guide actualisé](../archives/nettoyage_20261103/output/standard_resistors_20261030/index.html) · [Schémas PDF](../archives/nettoyage_20261103/output/standard_resistors_20261030/schemas_compacts.pdf).
