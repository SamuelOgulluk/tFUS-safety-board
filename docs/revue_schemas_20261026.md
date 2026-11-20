> Historique : les corrections du 26 octobre sont appliquees. Voir [la revision actuelle et ses limites](corrections_schemas_20261026.md) ; les valeurs et circuits de ce document de revue ne decrivent pas tous le schema courant.

# Revue électrique des schémas — 26 octobre 2026

**Périmètre : six feuilles actives, 298 repères, 103 condensateurs. PCB expérimental exclu de l'analyse et de la conclusion, conformément à la précision de l'utilisateur.** Aucun changement des schémas ni du firmware pendant cette revue. Aucun essai physique. La netlist fraîche est identique électriquement à la dernière révision du 23 octobre.

La revue porte sur le câblage, les filtres, l'acquisition, les seuils, le démarrage et la chaîne de blank. Une conclusion de sûreté médicale reste conditionnée par les limites physiques du système, l'analyse des défauts et les essais. La carte ne mesure pas directement l'exposition acoustique du patient. Le coupleur reste non choisi ; les plafonds en watts restent ouverts.

## Résultat et actions prioritaires

Les valeurs des filtres RMS rapides sont **cohérentes nominalement** avec la cible de projet 200 kHz–2 MHz et des impulsions de référence ≥100 µs. Cette cible ne constitue pas une restriction matérielle de durée. Il n'y a pas de raison démontrée de grossir systématiquement ces condensateurs.

Les points à corriger ou à fermer sur le schéma sont :

1. **Acquisition MCP3208 :** qualifier R40/R41=1 kΩ avec C66/C67=1 nF et le véritable temps d'acquisition. Le modèle nominal met en évidence un risque de plusieurs LSB après un changement important de niveau. **Candidat simple : R40/R41=100 Ω**, conserver 1 nF, puis vérifier la stabilité du MCP6004 et l'établissement. Cette proposition n'est pas appliquée dans cette revue.
2. **Comparaison de moyenne :** remplacer U51 MCP6562 par un comparateur de précision, sans augmenter le nombre de boîtiers. Le TLV9032DR est un candidat au même brochage SOIC-8, à examiner avec ses marges de bruit et son absence d'hystérésis interne. Cela ne résout pas les limites du convertisseur RMS lent.
3. **Moyenne matérielle :** U59 LTC1966 ne peut pas être validé pour des profils d'impulsions arbitraires simplement en réglant C128. Il faut soit démontrer un domaine admissible suffisamment large avec des marges, soit revoir cette fonction de mesure de puissance moyenne.
4. **Alimentations :** coordonner un 5 V plus précis et une supervision dont toutes les tolérances laissent une marge avant la sortie de la plage RF 4,75–5,25 V. Une modification isolée de R19 ne ferme pas ce problème.
5. **Démarrage des ADL5511 :** traiter ENBL séparément de la montée du 5 V si sa rampe n'est pas garantie. Un signal logique 3,3 V ne satisfait pas leur niveau haut garanti de 3,6 V.
6. **Validité de la protection :** diagnostiquer les défauts qui donnent une fausse puissance faible, et établir le comportement au démarrage et en alimentation partielle. Le watchdog ne couvre pas ces défauts de mesure.

Ces actions concernent le schéma. Aucune remarque de placement, de routage ou d'empreinte du PCB d'essai n'est retenue comme motif de cette conclusion.

## Filtres RMS : valeurs et fonction réelle

Les équations et les résistances internes nominales proviennent de la [fiche ADL5511 Rev. E](https://www.analog.com/media/en/technical-documentation/data-sheets/adl5511.pdf), sections fonctionnement à basse fréquence et filtrage. Les résistances internes ne disposent pas ici d'une borne de tolérance exploitable : les valeurs suivantes restent nominales.

- **C18/C20=100 nF** : couplage vers RFIN, réactance de 7,96 Ω à 200 kHz. La coupure dépend de l'impédance du détecteur et de la source ; le calcul `75 Ω×100 nF` ne représente pas le réseau complet. R6/R7=75 Ω sont le réseau de terminaison, pas le diviseur rapide. Le choix de couplage/atténuation reste à fermer.
- **C19/C21=1 nF, FLT1** : avec 10 kΩ et 5 pF internes, τ=10,05 µs, fc=15,84 kHz. Le rapport 200 kHz/fc=12,63 satisfait nominalement le critère d'écartement d'environ dix entre porteuse et pôle de référence.
- **C25/C26=4,7 nF, FLT2** : τ=1,880 µs, fc=84,65 kHz.
- **C24/C27=8,2 nF, FLT3** : τ=2,050 µs, fc=77,63 kHz. FLT2/FLT3 filtrent la voie **VENV, inutilisée**. Ne pas compter leur atténuation comme celle de la sortie VRMS et ne pas les intégrer au délai de la protection RF directe.
- **C22/C23=22 nF, FLT4** : τ=8,808 µs et fc=18,07 kHz selon le pôle interne 400 Ω. Une impulsion de 100 µs représente 11,35 fois ce τ. Cela établit un ordre de grandeur, pas une précision d'énergie ni un temps de réponse garanti du convertisseur non linéaire.
- **C3/C4=100 pF, R1/R2=10 kΩ et R8/R9=20 kΩ** : fc≈237,2 kHz et τ≈0,671 µs dans le modèle de sortie sourceuse de 100 Ω. Le rapport entre le terminal VRMS brut et Analog1/2 est nominalement 2/3 ; inclure l'impédance de sortie du détecteur change la référence de ce rapport. La capacité d'entrée du buffer et la capacité parasite s'ajoutent aux 100 pF.
- **C66/C67=1 nF avec R40/R41=1 kΩ** : pôle externe nominal de 159,15 kHz. Ce pôle seul ne valide pas la prise d'échantillon de l'ADC.

Les X7R ne se limitent pas à leur tolérance initiale de 5 ou 10 % : température, polarisation et vieillissement influencent leur capacité. Les calculs sauvegardés séparent tolérance initiale et contributions non bornées. Les condensateurs C0G restent préférables pour les petits filtres précis déjà spécifiés ainsi.

### Énergie après filtrage de la tension RMS

Le modèle testé considère une **impulsion rectangulaire de tension déjà issue du détecteur**, un buffer idéal, C3 puis le filtre R40/C66, et intègre toute la décroissance. Il ne remplace pas le modèle interne ADL5511 et ne s'applique pas tel quel au chemin ADC interne STM32.

Pour deux constantes τ1 et τ2, le rapport entre l'intégrale du carré après filtrage et celle avant filtrage est :

`1 − [τ1³(1−exp(−T/τ1)) − τ2³(1−exp(−T/τ2))] / [T(τ1²−τ2²)]`

Avec τ1=0,671 µs et τ2=1 µs, la sous-estimation de cette illustration vaut **1,27 % pour 100 µs**, 0,635 % pour 200 µs et 0,254 % pour 500 µs. À 20 µs, elle atteint 6,35 %. Une intégration numérique indépendante reproduit la formule. Cela justifie de garder des filtres rapides après extraction RMS ; cela ne constitue pas le budget total d'erreur du système.

Le MCP6004 ajoute sa dynamique et son offset. La fiche indique un GBW typique de 1 MHz, une vitesse typique de 0,6 V/µs et des précautions pour les charges capacitives. [MCP6004, caractéristiques et §4.3](https://ww1.microchip.com/downloads/aemDocuments/documents/MSLD/ProductDocuments/DataSheets/MCP6001-1R-1U-2-4-1-MHz-Low-Power-Op-Amp-DS20001733L.pdf). La validation complète doit inclure ces effets, la cadence et la phase de l'acquisition.

## MCP3208 : le réservoir de 1 nF doit être vérifié avec l'échantillonneur

La [fiche MCP3208, §4.0/4.1 et figure 4-1](https://ww1.microchip.com/downloads/en/DeviceDoc/21298e.pdf) donne un condensateur d'échantillonnage typique de 20 pF, une résistance de commutation typique de 1 kΩ, environ 7 pF à l'entrée et une acquisition pendant 1,5 période SPI.

Le calcul à deux nœuds part d'un réservoir externe déjà à la bonne tension et d'un écart initial **illustratif** de 3 V sur le condensateur interne. Ce n'est pas une affirmation sur l'état exact de l'array SAR après chaque conversion. Source idéale, valeurs internes typiques, aucune erreur propre de conversion incluse :

- R=1 kΩ, C=1 nF, SPI 656,25 kHz : acquisition 2,286 µs ; erreur résiduelle du modèle **6,56 mV**, soit 8,96 LSB avec VREF=3 V.
- Même réseau, SPI 250 kHz : 6 µs ; erreur 0,177 mV, soit 0,241 LSB.
- R=100 Ω, C=1 nF, SPI 1 MHz : le modèle idéal laisse une erreur de charge très faible ; ce résultat ne comprend pas le buffer réel, ses charges simultanées, les tolérances internes ou le bruit.

La capacité de réservoir peut donc créer une récupération lente malgré une fréquence de coupure apparemment élevée. Le fichier de monitoring existant effectue une conversion jetée puis une conversion utile ; cela aide certains transitoires, mais n'est pas une preuve générale d'établissement avec toutes les séquences SAR. Aucun firmware n'est modifié ici.

Les réservoirs C68–C73 de 100 nF ont un autre compromis : petit saut de charge mais récupération plus lente. Garder une lecture lente de ces niveaux et tenir compte de l'ordre des canaux. Les 12 bits sont une résolution, pas une exactitude : les seuls maxima offset/gain/INL de la variante C représentent déjà un budget arithmétique non calibré de 10 LSB, avant référence et buffer. Le MCP3208 reste une voie de suivi ; la protection rapide matérielle ne passe pas par ces conversions.

## Voies RF directes J1 et J2

C40/C81=100 nF et les diviseurs 2,2 kΩ/2,2 kΩ donnent une atténuation voisine de 1/2 ; leur passe-haut simplifié est à 361,7 Hz. Il ne gêne pas nominalement une porteuse à 200 kHz. R10/R62=47 Ω isolent les sorties des buffers des capacités des comparateurs.

Un calcul nodal inclut les deux branches, leur référence commune R13/R14 et C41+C42=1,1 µF, ainsi qu'une capacité d'entrée. Avec 2,5 pF par entrée et une tension imposée au connecteur, le gain à 2 MHz est **0,49970**. Avec 12,5 pF, il devient **0,49268** ; avec 52,5 pF, **0,40463**. Les deux derniers cas sont des sensibilités, pas des capacités observées sur la carte. La faible impédance de la référence commune limite le couplage entre voies dans ce modèle.

L'[OPA810](https://www.ti.com/lit/ds/symlink/opa810.pdf) est stable en gain unité ; sa capacité d'entrée et sa charge doivent entrer dans l'analyse. Le calcul passif ci-dessus ne simule ni sa bande fermée, ni son écrêtage. Les résistances de 2,2 kΩ peuvent être conservées comme candidat nominal ; les remplacer par 470 Ω serait une option de moindre sensibilité capacitive, mais modifierait la charge du prélèvement RF. Ce changement n'est pas justifié sans le coupleur et ses marges.

La chaîne ne peut pas promettre la capture d'un dépassement de durée arbitrairement petite. À 2 MHz, une sinusoïde dépassant son seuil de 0,01 % reste au-dessus de ce seuil environ 2,25 ns par crête ; à +1 %, environ 22,4 ns. Ces chiffres sont géométriques, avant les délais des comparateurs et portes. Il faut spécifier un surcroît d'amplitude et une durée minimale capturable, puis mesurer cette chaîne. Cela n'ajoute pas de limite de durée de tir.

## Seuils et leurs filtres de relecture

Les quatre réseaux instantanés ont été vérifiés à partir de leurs véritables références de composants, y compris C91/C92 pour J2. Les charges ADC et MCU sont prises en compte dans un réseau de trois nœuds ; les réponses des deux ports sont symétriques.

Les seuils nominaux sont conservés :

`VHI = 1,164958 + 0,0890028 × VDAC`

`VLO = 0,828101 + 0,0785040 × VDAC`

Pour un échelon normalisé, le modèle atteint une erreur inférieure à une demi-LSB 12 bits après **4,53 ms au comparateur HI**, 4,64 ms à sa lecture ADC, et **9,20 ms à sa lecture MCU**. Pour LO : 4,37 / 4,48 / 9,18 ms. Ce sont des temps de stabilisation après changement de consigne ; **ils ne sont pas le délai de détection d'un dépassement RF avec des seuils déjà stables**.

Le précédent ordre de grandeur de 9,1 ms reste utile pour le suivi, mais n'était pas une borne exacte commune aux trois nœuds. Un protocole futur doit préparer les DAC, attendre une durée avec marge, vérifier les lectures puis autoriser le tir. CONFIG_VALID est un signal logiciel, pas la preuve matérielle qu'un tel protocole a été exécuté.

## Moyenne de puissance J1 : recalcul et limites structurelles

La [fiche LTC1966](https://www.analog.com/media/en/technical-documentation/data-sheets/1966fb.pdf), §Input/Output Impedance et Crest Factor, permet les distinctions suivantes :

- Le rapport résistif entre VRMS_J1_RAW et l'entrée U59 est **0,180999**, avec résistance de source ≈18,10 kΩ. Son entrée est échantillonnée ; le modèle de résistance moyenne de 8 MΩ **ne donne pas le gain des échantillons convertis**. La valeur 0,180591 du précédent rapport ne doit donc pas servir de coefficient de calibration du convertisseur. Le modèle simple 6 kΩ+18,10 kΩ et 2,5 pF donne environ 60 ns face à 2,5 µs d'acquisition typiques ; la capacité ajoutée doit rester faible.
- L'impédance ouverte typique de 170 kΩ et son effet en boucle fermée de 85 kΩ expliquent le modèle idéal : `d(Vout²)/dt ≈ (Vin²−Vout²)/(85 kΩ×C128)`. Avec 100 µF, τ idéal dans le domaine de puissance vaut **8,5 s**, plage RC 6,75–10,45 s avec 75–95 kΩ et C±10 %. Cette déduction cesse d'être une garantie au démarrage ou en saturation.
- Pour une enveloppe idéale à zéro entre impulsions : `CF=1/√D`. À 1 % de rapport cyclique, CF=10 ; à 0,1 %, CF=31,6. Le fabricant documente une possible sous-estimation ou surestimation au-delà du domaine de facteur de crête du composant. Le filtrage rapide amont et l'offset changent les valeurs réelles, sans démontrer leur innocuité.

La bande annoncée à ±1 % est de 6 kHz : une enveloppe d'impulsions de 100 µs ne se caractérise pas seulement par sa fréquence de répétition. Les fronts et leurs harmoniques doivent entrer dans la qualification.

Il faut donc une décision sur la fonction moyenne ; changer 100 µF en 120 µF n'élimine pas ce mécanisme. Le lissage de tension VRMS par un RC seul ne constitue pas non plus un calcul de puissance moyenne : il faut moyenner une grandeur proportionnelle à la puissance.

Le seuil nominal U60/réseau R133–R135 reste **9,35–102,82 mV en gain 1**, et non une plage linéaire jusqu'à 132,8 mV. La précision actuelle du MCP6562 est insuffisante en bas de plage. Un [TLV9032DR](https://www.ti.com/lit/ds/symlink/tlv9032.pdf) est un candidat sans nouveau boîtier : brochage compatible, sortie push-pull, offset maximum de ±2 mV sur la plage thermique aux conditions spécifiées. Il n'a pas d'hystérésis interne ; bruit et commutation lente doivent être évalués. La révision H a supprimé la fonction POR du document : ne pas reprendre cette promesse depuis une ancienne page commerciale. Ce remplacement n'est pas appliqué ni qualifié ici.

U51B surveille AVG_J1_IN autour de 0,794 V ; il peut détecter certains défauts du diviseur, mais pas un facteur de crête excessif ou C128 court-circuité. Aucun ADC ne lit directement AVG_J1_RMS dans le schéma actuel. Un autotest doit réellement vérifier la mesure et sa mémoire, pas seulement la commande de blank.

## Supervision, démarrage et autres filtres

Les superviseurs sont des [TPS3808G01](https://www.ti.com/lit/ds/symlink/tps3808.pdf). Avec leur précision ±2 %, résistances dans une enveloppe ±0,5 % et courant SENSE ±25 nA, la coupure 5 V reste comprise dans l'enveloppe **4,677–4,964 V**, nominal 4,8195 V. Elle peut donc laisser les circuits RF fonctionner sous leur minimum garanti. Les enveloppes des autres rails sont 3,071–3,256 V et 2,356–2,496 V.

Pour fermer les marges, il faut pouvoir satisfaire simultanément `VUV_min > 4,75 V` et `VUV_max < V5_min_normal`, avec marge pour la dynamique. Le régulateur actuel autorise lui-même 4,75 V au minimum : aucune tolérance positive de supervision ne permet de garantir ces deux exigences sur toute cette plage. Il faut resserrer la régulation et/ou changer la supervision ; il manque également une surveillance des surtensions.

Les SENSE C51/C103/C106=1 nF donnent des τ nominaux de **9,16 / 8,72 / 8,33 µs**. Ces filtres retardent la réaction aux chutes ; il faut les compter avec le délai du superviseur et ne pas traiter le rail comme un signal binaire instantané.

Pour la libération de RESET, la formule fabricant `tD=C_T/(175 nF/s)+0,5 ms` donne : **189,1 ms** pour C52=33 nF et **57,64 ms** pour C105/C108=10 nF, valeurs typiques avant tolérances. Ces délais servent à la remise en service, pas à autoriser une poursuite d'émission après défaut.

C126=1 µF avec R124=22 kΩ donne **22 ms à l'appui** et **32 ms au relâchement** via R105=10 kΩ. Les seuils Schmitt déterminent les instants effectifs. L'ACK maintenu ne crée pas un nouveau front après un défaut ; les marges de mise sous tension et de propagation ne sont pas prouvées par ce modèle.

Le 5 V est relié directement à ENBL et VPOS des deux ADL5511. Leur fabricant impose une rampe de moins de 20 ms avec ce branchement et un niveau haut ENBL garanti à 3,6 V. Une piste simple à étudier consiste à piloter **ENBL seulement, broche 4**, par un PWR5_OK ramené au domaine 5 V grâce à une sortie adaptée, en laissant VPOS broche 15 au 5 V. Ne pas brancher simplement PWR5_OK=3,3 V sur ENBL. Cette piste doit être vérifiée avec le superviseur retenu et toutes ses charges ; elle n'est pas câblée pendant la revue.

Les condensateurs de découplage et de référence restants ont tous été identifiés et classés. Leur présence au schéma n'est pas une garantie de stabilité sur le futur montage. **C81 exige ≥25 V au schéma, mais sa référence d'achat actuelle CL10B104KO8NNNC est donnée pour 16 V par Samsung** : incohérence de sélection à corriger, sans conclure que 16 V serait à lui seul la cause d'une panne dans la plage normale. [Fiche produit Samsung](https://product.samsungsem.com/mlcc/CL10B104KO8NNN.do).

## Défauts et chaîne de coupure

La topologie logique déjà vérifiée le 23 octobre reste inchangée : dépassement J1/J2, défaut de moyenne, watchdog ou interlock effacent l'autorisation, puis ARMED ; l'acquittement physique est nécessaire après les défauts matériels. Les retours GATE vers le STM32 passent désormais par 10 kΩ. L'ERC frais du 26 octobre ne signale aucune violation selon les règles configurées ; il ne vérifie pas les mécanismes analogiques ci-dessus.

Le dossier doit encore couvrir notamment :

- détecteur ou R129 bloquant l'entrée moyenne à zéro, C128 en court-circuit ou ouvert, prélèvement RF débranché ;
- ADC défaillant chargeant un seuil via R42–R45, référence erronée, écriture DAC incomplète ;
- microcontrôleur externe alimenté alors que la carte ne l'est pas, notamment les lignes SPI directement reliées à des composants sans isolation d'alimentation démontrée ;
- démarrage, montée lente, perte d'un seul rail, sorties de portes hors de leur plage d'alimentation garantie et propagation des impulsions brèves de défaut ;
- STOP local normalement ouvert versus boucle NF J17, fil SHUTDOWN rompu, relais collé, PTT TOMCO actif ;
- erreur logicielle maintenant un heartbeat valide : le watchdog ne sait pas la distinguer d'une exécution correcte.

Ces cas sont des mécanismes à analyser/tester, pas une liste de pannes toutes démontrées sur un montage. L'indépendance vis-à-vis du calcul STM32 ne signifie pas une tolérance à toute panne matérielle. Une preuve de sûreté nécessite des critères d'acceptation chiffrés, une analyse de risques du système et une revue indépendante compétente. Aucune conformité médicale n'est attribuée par cette revue.

## Preuves et reproduction

- `tmp/revue_schema_20261026.xml` : export frais des schémas.
- `tmp/revue_schema_20261026_erc.json` : contrôle ERC, zéro violation configurée.
- `docs/revue_schemas_20261026_calculs.json` : valeurs, modèles, hypothèses, réponses par nœud et empreintes SHA-256 des six sources.
- `docs/revue_schemas_20261026_condensateurs.csv` : inventaire exhaustif des 103 condensateurs, fonction, réseaux, tolérance indiquée et MPN proposé.
- `tools/review_schematic_20261026.py` : calculs nodaux, échantillonnage, tolérances et contrôle analytique/numérique de l'intégration d'énergie. Il n'ouvre pas le PCB et ne modifie aucune source électrique.

Les valeurs proposées restent distinctes des valeurs actuellement câblées. Aucun changement de durée maximale des tirs ni développement firmware n'est effectué.
