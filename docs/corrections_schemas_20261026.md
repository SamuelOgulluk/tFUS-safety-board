# Corrections des schémas — 26 octobre 2026

Corrections appliquées aux six feuilles actives, après choix par l'utilisateur d'une mesure analogique de puissance avec mise au carré explicite. **Schéma de développement, non libéré pour fabrication ni pour usage médical.** Aucun travail sur le PCB expérimental ou le firmware. Sauvegarde avant intervention dans `tmp/before_corrections_20261026/`.

## Modification de la mesure moyenne J1

U59 LTC1966 est remplacé par **AD734BNZ**, connecté en multiplieur avec dénominateur interne fixe de 10 V : X1 et Y1 sur VRMS_J1_RAW, X2/Y2 à la masse, W relié à Z1, Z2 à la masse, U0/U1/U2 à la masse, DD et ER non connectés. Le brochage est enregistré dans la bibliothèque locale avec la fiche fabricant. Il n'y a plus de second convertisseur RMS lent dont il faudrait borner le facteur de crête. Les deux ADL5511 J1/J2 restent présents.

La sortie vaut nominalement `W = VRMS_J1_RAW² / 10 V`. **R140=1 MΩ et C128=10 µF film 5 %** réalisent le lissage analogique. Le candidat C128 est WIMA **MKS4C051005F00JSSD**, 63 V, 26,5 × 8,5 × 18,5 mm, pas 22,5 mm, construit suivant les codes du catalogue fabricant. L'offre exacte et les caractéristiques du lot restent à qualifier ; l'ancien prix/MOQ du 100 µF n'est pas repris.

U61 OPA2192 fournit une référence négative de −2,5 V avec R128/R129=100 kΩ, et un étage non inverseur de gain 1,1 avec R141=10 kΩ/R142=100 kΩ. **Le décalage de +0,25 V est ajouté après le filtre**, sans rampe lente de ce décalage au démarrage :

`Vmon = 0,25 V + 0,11/V × LPF_τ=10s(VRMS_J1_RAW²)`

Pour une tension RMS proportionnelle à la racine de la puissance RF, Vmon moins son zéro calibré est donc proportionnel à une moyenne exponentielle de puissance. À 10 s d'un échelon, le filtre a parcouru 63,2 % du changement ; il ne s'agit pas d'une moyenne rectangulaire des dix dernières secondes. L'enveloppe RC calculée est **9,481 à 10,521 s**, avec R±0,2 % et C±5 %, avant effets de fuite/température et courant de polarisation. Les condensateurs du premier ADL5511 conservent leurs valeurs.

R143=47 kΩ et D3 BAV199 limitent l'exposition du comparateur à une défaillance de la sortie alimentée en ±12 V. La faible fuite des diodes doit entrer dans le budget d'erreur. TP31 donne le signal au carré et TP32 le signal de moyenne tamponné pour essais de banc. Ces points ne constituent pas un autotest automatique.

## Comparaison et consigne

U51 est remplacé par **TLV9032DR**, compatible en brochage SOIC-8 avec l'ancien MCP6562. La voie A compare toujours la mesure à la consigne du DAC indépendant U60 ; son défaut intervient dans la chaîne matérielle mémorisée. Il n'y a ni ajout de temporisateur de tir ni calcul de protection moyenne dans le STM32.

R133=2,49 kΩ, R134=10 kΩ et R135=1 kΩ donnent :

`Vlim = 0,166488 V + 0,267451 × VDAC_AVG`

Avec U60 en gain 1 et référence 2,5 V, la plage nominale est **0,16649 à 0,83512 V**. Les codes faibles, sous le zéro de mesure augmenté de ses marges, interdisent l'armement. Le réglage zéro du DAC est donc bloquant nominalement. Une configuration de DAC cherchant à dépasser sa plage linéaire ne fournit pas un seuil précis ; le plafond résistif au rail DAC de 3,3 V vaut nominalement 1,04908 V. Les anciennes formules du seuil RMS lent sont obsolètes.

La conversion en watts est **ouverte**, le coupleur et l'atténuation n'étant pas choisis. Le réglage final doit tenir compte de la calibration et d'une marge couvrant la sous-estimation maximale. La fiche AD734 donne notamment un offset Z pouvant atteindre 50 mV sur sa plage thermique ; ses chiffres de précision sont principalement spécifiés en ±15 V. Le fonctionnement en ±12 V est permis, mais ses erreurs doivent être caractérisées à cette alimentation. **Cette modification rend le calcul correct dans son principe ; elle ne démontre pas une précision médicale aux faibles puissances.** Le premier détecteur RMS, ses offsets et sa réponse aux impulsions doivent aussi être qualifiés.

Le TLV9032 n'a pas d'hystérésis interne et la révision H ne promet pas de POR. La mémorisation du défaut empêche un réarmement automatique après franchissement ; bruit et commutations lentes restent à vérifier. Ses bornes d'offset sont ±1,5 mV à 25 °C et ±2 mV sur la plage thermique, aux conditions de la fiche.

## Alimentations et démarrage

U7 devient **TPS7A2601DRVR**, réglé par R138=30,3 kΩ/R139=10 kΩ : 4,9972 V nominal. C12=2,2 µF ≥25 V et C13=4,7 µF ≥16 V ont une exigence de capacité effective ≥1 µF. Le pad thermique est relié à la masse. U1, régulateur 3,3 V, reste inchangé.

U63/U64 **TPS3702AX33DDCR**, SET haut, surveillent séparément la sous-tension et la surtension du 5 V. R146/R147=493 Ω/1 kΩ règlent la sous-tension, R148/R149=536 Ω/1 kΩ règlent la surtension. Leurs sorties open drain sélectionnées rejoignent STOP_N et donc MR de U18. Les sorties inutilisées sont explicitement non connectées. La bibliothèque locale corrige leur type électrique en collecteur ouvert d'après le fabricant.

Le calcul avec précision des superviseurs ±0,9 %, hystérésis maximale, courant SENSE et résistances dans une enveloppe totale ±0,2 % donne :

- Régulation 5 V : **4,93238–5,06238 V**.
- Déclenchement UV : **4,77860–4,87901 V** ; libération UV au plus 4,91769 V.
- Déclenchement OV : **5,11651–5,22481 V** ; libération OV au moins 5,07520 V.

Ces bornes statiques restent à l'intérieur de 4,75–5,25 V et permettent le fonctionnement dans l'enveloppe normale du régulateur avec les hypothèses indiquées. **Les marges restantes sont de quelques dizaines de millivolts ; elles ne couvrent pas une variation arbitrairement rapide du rail.** Les délais de supervision, le bruit et les transitoires doivent être mesurés. Un délai typique n'est pas traité comme une borne maximale.

R19=100 kΩ abaisse la surveillance redondante de U18 ; U18 conserve son délai de libération et l'arrêt local. R85=48,7 kΩ conserve une marge de libération pour la référence matérielle 2,5 V. Les nouvelles résistances de précision ont une exigence de TCR ≤10 ppm/K et de tolérance totale ≤0,2 % ; ces exigences doivent être satisfaites par la sélection d'achat. Le watchdog et les autres chaînes existantes restent présents.

Les ADL5511 ne sont plus activés par leur alimentation VPOS : U53E, auparavant inutilisé, inverse PWR5_OK ; U66 **SN74AHCT1G14DBVR**, alimenté en 5 V, fournit l'inversion complémentaire et la commande RF_RMS_EN5V. Les entrées Schmitt acceptent les transitions lentes et le domaine 3,3 V commande un niveau 5 V tamponné. PWR5_OK et sa résistance R21 restent dans le domaine 3,3 V. VPOS des détecteurs reste au 5 V. La commande ENBL demande un niveau garanti de 3,6 V ; une sortie STM32 directe ne suffit pas.

U62 **LTC3261EMSE#PBF** produit NEG12 à partir du +12 V, en mode continu 500 kHz. Ses condensateurs d'entrée/sortie valent 10 µF ≥25 V et son condensateur volant 1 µF ≥25 V. Le pad exposé est à la masse. U65 TPS3700 surveille le +12 V : UV calculée 9,516–9,924 V et OV 14,274–14,687 V. U51B, réutilisé, surveille la disparition de NEG12 avec R144=10 kΩ/R145=60,4 kΩ et la référence R130/R131 existante. Son déclenchement est calculé pour une magnitude de NEG12 de **9,300–9,727 V** avec les hypothèses de référence et résistances enregistrées. Il provoque HW_AVG_RANGE_TRIP puis le blank mémorisé. L'AD734 demande au moins ±8 V pour fonctionner.

Ces surveillances ne couvrent pas tous les courts-circuits possibles entre rails. L'alimentation négative et la chaîne de mesure doivent entrer dans l'analyse de défauts. Le budget thermique du régulateur doit inclure le courant maximal réel et une éventuelle Nucleo alimentée par J5 : à 150 mA, (12−5)×I représente 1,05 W. La résistance thermique publiée de 73,3 °C/W dépend du montage de référence ; elle ne valide pas un futur PCB. La connexion USB/alimentation externe de la Nucleo et les alimentations partielles restent à qualifier.

## ADC et nomenclature

R40/R41 passent de 1 kΩ à **100 Ω**, C66/C67 restant à 1 nF. Les deux mesures RMS restent reliées au MCP3208 et au STM32 via les buffers existants. Dans le modèle nominal à source idéale déjà utilisé par la revue, le résidu de charge de l'échantillonneur tombe de 6,56 mV à 656,25 kHz avec 1 kΩ à environ 43 nV à 1 MHz avec 100 Ω. Ce dernier chiffre n'est pas une prédiction de précision réelle : bruit, buffer, stabilité et tolérances internes ne sont pas modélisés. Les autres canaux ADC et leurs filtres restent inchangés.

La proposition d'achat C81 en 16 V est retirée ; le candidat **GRM188R71H104JA93J** est un 100 nF X7R 50 V 5 % en 0603. Son prix et son conditionnement ne sont pas supposés validés. Les anciens prix des composants remplacés sont retirés du sous-total, et les pièces nouvelles sans offre exacte sont signalées sans prix inventé. Le budget conserve la date réelle de ses prix du 23 octobre.

## Vérifications réalisées et limites ouvertes

Le projet comporte toujours **six feuilles**, maintenant **333 repères**. Les composants ajoutés et leurs condensateurs restent regroupés sur les feuilles existantes. La netlist native, l'export XML et le PDF sont régénérés. Le contrôle ERC configuré signale **zéro violation**. Une comparaison des partitions de connexions vérifie que les broches préexistantes hors modifications autorisées conservent exactement leurs connexions ; des assertions supplémentaires vérifient le carré, le filtre, le décalage après filtre, les alimentations, les comparateurs et le lien à la coupure. Le PDF est relu visuellement. Ces contrôles ne simulent pas le comportement analogique complet.

Le point « validité de la mesure en défaut » de la revue **reste partiellement ouvert**. La surveillance des nouveaux rails et les points de test sont ajoutés, mais aucun autotest matériel automatique n'est présenté comme réalisé. En particulier : un détecteur bloqué bas, C128 court-circuité, une entrée de multiplieur en défaut ou un prélèvement RF débranché peuvent sous-estimer la puissance. Les seuils rapides peuvent aussi être affectés par une référence ou un ADC en défaut. Une procédure de banc doit injecter des niveaux connus, vérifier TP31/TP32 et la coupure effective, puis tester la mémoire/décroissance, les pertes de rails, les alimentations partielles et les défauts plausibles. Elle doit inclure les deux voies RF rapides et la chaîne complète jusqu'à l'amplificateur.

Il reste à fixer le coupleur, calibrer les seuils en watts, borner les erreurs sur toute la plage de température et de profils RF, vérifier la dissipation et qualifier le comportement en défaut. La mesure électrique ne démontre pas à elle seule l'exposition acoustique du patient. **Aucune conformité médicale ni tolérance à toute panne unique n'est attribuée par cette correction.**

## Sources fabricant et reproduction

- [AD734, brochage, carré, dénominateur et spécifications](https://www.analog.com/media/en/technical-documentation/data-sheets/AD734.pdf).
- [OPA2192, alimentation et erreurs](https://www.ti.com/lit/ds/symlink/opa2192.pdf).
- [LTC3261, mode continu et condensateurs](https://www.analog.com/media/en/technical-documentation/data-sheets/3261fb.pdf).
- [WIMA MKS4, valeurs, dimensions, codes et isolation](https://www.wima.de/wp-content/uploads/media/e_WIMA_MKS_4.pdf).
- [TLV9032 révision H, brochage, défauts d'entrée et offset](https://www.ti.com/lit/ds/symlink/tlv9032.pdf).
- [BAV199, brochage et fuite](https://assets.nexperia.com/documents/data-sheet/BAV199.pdf).
- [TPS7A26, réglage et contraintes thermiques](https://www.ti.com/lit/ds/symlink/tps7a26.pdf).
- [TPS3702, seuils et hystérésis](https://www.ti.com/lit/ds/symlink/tps3702.pdf).
- [TPS3700, seuil négatif réel et brochage](https://www.ti.com/lit/ds/symlink/tps3700.pdf).
- [ADL5511, alimentation et ENBL](https://www.analog.com/media/en/technical-documentation/data-sheets/adl5511.pdf).
- [SN74AHCT1G14, traduction logique et niveaux](https://www.ti.com/lit/ds/symlink/sn74ahct1g14.pdf).
- [C81 candidat 50 V, fiche distributeur](https://www.digikey.com/en/products/detail/murata-electronics/GRM188R71H104JA93J/7927538).

Calculs et empreintes des sources : `docs/corrections_20261026_calculs.json`. Reproduction : `tools/apply_schematic_corrections_20261026.py` utilise explicitement la sauvegarde de cette opération, puis exporter la netlist XML et exécuter `tools/verify_corrections_20261026.py`. Ce script ne lit pas le PCB. Budget : `tools/sync_budget_corrections_20261026.py`.
