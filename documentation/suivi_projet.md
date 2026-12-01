> État actuel au 3 novembre 2026 : [guide à jour](guide_carte_illustre.md), sept feuilles, 57 groupes et 308 repères. Firmware développé et compilé, calibration et qualification sur carte encore nécessaires. Les sections ci-dessous sont historiques.

> Revision active du 29 octobre 2026 : [architecture simplifiee](architecture_simplifiee_20261029.md), 356 composants, 43 circuits integres. Une seule memoire ARMED, rearmement au bouton ; les anciennes commandes Reset/ARM et relectures paralleles ne s appliquent plus. Les sections datees ci-dessous sont historiques.

## Revision du 26 octobre 2026

Moyenne J1 par mise au carre explicite et filtre analogique de 10 s, acquisition ADC corrigee, comparaison et supervision revues. Six feuilles, 333 reperes. PCB experimental et firmware exclus. La qualification medicale et certains diagnostics de panne restent ouverts. [Details et preuves](corrections_schemas_20261026.md).

# Projet de PCB — boîtier de sécurité RF pour chaîne tFUS / MBN

> **Précision utilisateur du 26/10/2026 :** le PCB existant sert uniquement à des essais et est hors périmètre. La [revue actuelle porte sur les six schémas](revue_schemas_20261026.md), leurs filtres et protections. Aucune modification électrique/firmware pendant cette revue. Les conclusions historiques relatives à la préparation d'un PCB ne s'appliquent pas à cette demande.

> État prioritaire du 23/10/2026 : **non libéré pour fabrication / médical**. Voir [audit matériel et points bloquants](audit_medical_20261023.md). Calculs repris depuis la netlist courante, cinq corrections locales de composants et deux étiquettes supprimées, sans nouvelle feuille. Coupleur confirmé non choisi. Les sections historiques ci-dessous ne valent pas validation de la révision actuelle.

## Point de reprise

Dernière mise à jour : 6 octobre 2026.
Demande de départ : conserver le brief fourni et accompagner la conception du PCB de A à Z dans une conversation longue.
Étape actuelle : cadrage initial. Aucun choix de composant, schéma ou dimensionnement validé à ce stade.

## Sources conservées

- `documentation/brief_initial_original.txt` : copie intégrale du texte fourni, sans modification ; source de référence du cadrage initial.
- `todo - Feuille 1.csv` : liste de blocs, composants et spécifications déjà présente dans le dossier ; à examiner.
- `hardware/board_safety/board_safety.kicad_pro`, `.kicad_sch` et `.kicad_pcb` : fichiers KiCad déjà présents ; contenu et avancement à examiner.

Les chiffres, références de composants, affirmations réglementaires et hypothèses physiques du brief sont des informations fournies, à vérifier avant leur utilisation comme exigences validées. Leur conservation ne constitue pas une validation technique ou clinique.

## Intention et périmètre du brief

Concevoir, caractériser et intégrer un boîtier de sécurité entre un amplificateur RF Tomco BT00100-AlphaS-CW et un transducteur ultrasonore focalisé mono-élément. Le système s'intègre à un AWG et à un logiciel de neuronavigation MBN.

Objectifs annoncés :

- Bande RF de 200 kHz à 2 MHz, chaîne nominale de 50 ohms.
- Mesure de tension RF et de puissances incidente et réfléchie.
- Détection de surtension, surpuissance moyenne, impulsion trop longue et désadaptation.
- Décision de coupure matérielle indépendante du logiciel hôte.
- Objectif de coupure RF inférieur à 1 microseconde, à définir précisément puis démontrer expérimentalement.
- Inhibition Tomco, coupure par relais et inhibition AWG.
- Défaut mémorisé avec réarmement physique manuel.
- Boucle d'arrêt d'urgence sujet, supervision isolée, seuils programmables et relecture matérielle.
- Seuils issus de la caractérisation acoustique et de simulations MBN spécifiques au sujet.

Architecture proposée dans le brief : captation RF → conditionnement/détection → comparateurs et surveillance de durée → mémorisation du défaut → actionneurs de coupure. Le microcontrôleur assure configuration et télémétrie.

## Parcours de conception

1. Examiner les fichiers existants et clarifier l'usage prévu, les équipements et les interfaces.
2. Transformer le brief en exigences mesurables, préciser les états sûrs et les scénarios de panne.
3. Vérifier les documentations des équipements et composants ; établir les budgets électriques et temporels.
4. Définir l'architecture et dimensionner chaque bloc.
5. Réaliser et revoir le schéma KiCad, les protections, l'alimentation et les interfaces.
6. Choisir les empreintes, préparer la nomenclature et les règles de fabrication.
7. Placer et router le PCB, puis vérifier schéma, routage et contraintes.
8. Préparer les fichiers de fabrication et le plan de montage.
9. Mettre au point sur banc, étalonner et tester les défauts ainsi que les temps de coupure.
10. Documenter l'intégration et les preuves de validation nécessaires à l'usage prévu.

## Informations à préciser au démarrage technique

- Usage prévu : banc, recherche préclinique ou étude humaine ; cadre de validation applicable.
- Modèles exacts et documentations du Tomco, de l'AWG et du transducteur.
- Puissances et tensions maximales, impédance réelle du transducteur, fréquences et séquences prévues.
- Polarité, niveaux, état par défaut et délai réel de l'entrée Blanking / Inhibit.
- Définition du délai inférieur à 1 microseconde : événement de départ, point de mesure et extinction attendue.
- Alimentation, connectique, boîtier, contraintes de fabrication et budget.
- État du projet KiCad et matériel de mesure disponible.

## Journal des décisions

- 2026-10-06 : brief archivé intégralement ; création du suivi de projet.
- Aucun composant ni seuil de sécurité définitivement retenu.
- 2026-10-14 : l'utilisateur précise des tirs de l'ordre de la microseconde sans durée minimale fixée. Les valeurs de filtrage ADL5511 proposées ne sont pas validées pour la puissance pendant ces tirs ; 100 nF/22 nF sur FLT4 restent des configurations d'essai à caractériser. Distinguer moyenne/énergie et voie rapide de crête/durée, et tenir compte des périodes de 5 microsecondes à 200 kHz et 0,5 microseconde à 2 MHz.
- 2026-10-14 : dimensionnement de départ des passifs du prototype SAR pour 200 kHz–2 MHz, documenté dans [adaptation SAR basse fréquence](adaptation_sar_200kHz_2MHz.md). Valeurs calculées pour essais, sans modification KiCad ; durée minimale des tirs, niveau prélevé, calibration basse fréquence et sélection des relais statiques restent à définir. EP des ADL5511 doit être reliée à GND.
- 2026-10-14 : choix de la NUCLEO-F401RE pour le prototype reproduisant l'interface du moniteur SAR. Nouveau J5 proposé : 2x16, pas 2,54 mm, liaison par faisceau, alimentation E5V. Remplace la proposition initiale 2x6 et la suggestion 2x10 pour réserver ADC, I2C, SPI, timers et GPIO aux futurs capteurs. Voir [choix STM32 et brochage J5](choix_stm32_interface_j5.md). Adaptation du schéma et conditionnement ADC encore à effectuer ; ce choix ne remplace pas la candidature STM32G4 de SAFETY2.

## Continuité

Mettre ce fichier à jour à chaque étape importante : décisions, hypothèses vérifiées, points ouverts et prochaine action. Conserver le brief original inchangé. Pour reprendre dans une autre conversation, lire ce fichier et le brief original avant de poursuivre.

## Piste étudiée : circulateur RF

- 2026-10-06 : un circulateur pourrait dériver l'énergie réfléchie du transducteur vers une charge adaptée de dissipation, et donc réduire la puissance renvoyée vers l'amplificateur.
- Avis préliminaire : piste intéressante comme protection complémentaire de l'amplificateur, mais aucun modèle compatible n'est encore identifié pour la bande 200 kHz–2 MHz à la puissance visée. Les circulat​eurs ferrite commerciaux consultés couvrent surtout des bandes VHF/UHF et micro-ondes ; le fabricant MCLI annonce 380 MHz–40 GHz pour sa gamme standard. Tomco spécifie le BT00100-AlphaS-CW de 100 kHz à 30 MHz.
- Un circulateur ne remplace pas les mesures de puissance réfléchie et le déclenchement matériel : il masque en partie la désadaptation vue depuis l'amplificateur. Le monitoring doit donc être placé côté transducteur, et la troisième voie doit aboutir à une charge 50 ohms prévue pour dissiper la puissance réfléchie, avec marge thermique et vérification de la puissance moyenne/impulsionnelle.
- Avant de retenir cette option, demander une solution spécifiée sur toute la bande utile, avec puissance CW et crête, pertes d'insertion, isolation, adaptation, tenue à la charge et dissipation. Si aucune solution documentée n'existe, ne pas ajouter un circulateur générique ; garder coupleur directionnel + interlock et valider la protection de l'amplificateur avec Tomco.
- Sources fabricant consultées : Tomco, gamme standard CW ([BT00100-AlphaS-CW](https://www.tomcorf.com/our-products/standard-cw-amplifiers/)) ; MCLI, gamme de circulateurs ([plage annoncée 380 MHz–40 GHz](https://mcli.com/circulator-and-isolator/)).

## Protection contre la puissance réfléchie : état documenté de l'amplificateur

- 2026-10-06 : la fiche officielle Tomco du BT00100-AlphaS-CW indique une tolérance à VSWR 2:1 à pleine puissance sans foldback ; au-delà, elle annonce un foldback auto-réinitialisable, ainsi qu'un arrêt auto-réinitialisable contre les transitoires rapides réfléchis. La fiche donne un délai de chute de gate typique de 500 ns, à confirmer sur l'exemplaire et dans le montage réel.
- Conclusion : l'amplificateur a déjà des protections contre les désadaptations. Cela ne valide pas à lui seul la sécurité de l'installation ni celle du sujet, et l'auto-réinitialisation ne satisfait pas l'exigence de défaut mémorisé du boîtier envisagé. Ne pas annoncer le système comme sûr avant validation des seuils, de la détection, des temps réels de coupure, des modes de panne et du comportement de réarmement.
- À obtenir/confirmer auprès de Tomco : manuel correspondant à la révision de l'amplificateur, définition du seuil de réflexion/transitoire et des conditions d'essai, disponibilité et fonctionnement de l'interface REFL POWER LIMIT / VREFL / MISMATCH / SHUTDOWN, limites de charge ouverte/court-circuit, et statut de la protection de l'exemplaire précis.
- Source primaire : [fiche officielle Tomco BT00100-AlphaS-CW (DS006697C)](https://www.tomco.com.au/assets/standard_cw/DS006697C.pdf), pages 1 et 4.

## Cahier des charges matériel — fonctions à intégrer

Cette section transforme les quatre fonctions proposées en exigences à spécifier et vérifier. Elle ne signifie pas que le système est déjà conforme. Les limites numériques restent à fixer à partir du protocole acoustique, des simulations/mesures, de l'amplificateur réel et de la revue de sécurité applicable.

### 1. Surveillance de durée de tir (anti-CW)

- Exigence : toute émission RF doit dépendre d'une autorisation matérielle temporisée. Une impulsion ou rafale dépassant sa durée maximale autorisée déclenche immédiatement le défaut mémorisé et l'inhibition RF.
- Le maximum de 500 ms cité dans la proposition est un exemple à valider, pas une limite générale ITRUSST. Le registre de seuil doit être borné par le protocole validé ; valeur absente, invalide ou perte de configuration = inhibition.
- La limite doit être imposée par un timer matériel indépendant de l'OS hôte. Le MCU peut gérer la séquence, mais son blocage ne doit pas empêcher la coupure. Vérifier le comportement du signal de trigger AWG, de la voie GATE/BLANK de l'ampli, du relais de sortie et au démarrage/reset.
- Essais à prévoir : entrée trigger bloquée haut, répétition excessive, timer bloqué/horloge absente, perte secteur logique, reset MCU, sortie AWG continue ; mesurer le délai du premier événement au niveau RF effectivement éteint.

### 2. Limitation thermique et fenêtre glissante

- Exigence : imposer une enveloppe de dose/puissance moyenne sur des fenêtres de temps configurées et dérivées du protocole acoustique et du calcul thermique validé ; empêcher le démarrage si le budget de dose n'est pas disponible.
- L'affirmation « règle ITRUSST des 30 secondes » doit être précisée : le consensus biophysique 2025 indique pour W0 (puissance acoustique incidente) un moyennage sur l'exposition, avec une fenêtre de moyennage ne dépassant pas 30 s, motivée par la diffusion thermique du crâne. Ce n'est pas une règle universelle imposant un duty cycle donné ni un seuil général de 10–30 %.
- Le 10–30 % ne doit donc pas être codé comme seuil réglementaire fixe. Le seuil appliqué doit venir de l'enveloppe dosimétrique du cas considéré. Un duty cycle seul ne garantit pas l'échauffement : fréquence, pression, rendement transducteur, couplage, durée, crâne et géométrie comptent.
- La logique doit mesurer/compter les fenêtres pertinentes avec une horloge monotone ; définir les paramètres et l'erreur de mesure, reset/overflow, fenêtre glissante réelle ou fenêtres partitionnées, et comportement de défaut. La voie de coupure/limitation doit rester sûre en cas de gel MCU ; le calcul MCU peut superviser mais ne doit pas être l'unique barrière anti-CW.
- Vérification : injecter trains limites et cas adverses aux frontières des fenêtres, contrôler que l'énergie/durée réellement délivrée reste sous la consigne, puis comparer les estimations électriques à l'acoustique mesurée.

### 3. Mesure de réflexion / désadaptation

- Exigence : surveiller simultanément puissance incidente et réfléchie, déclencher un défaut matériel mémorisé sur seuil de réflexion, perte de signal attendu ou panne de capteur. Le seuil inclut un rapport P_rev/P_fwd et, si nécessaire, un plafond absolu P_rev ; le rapport seul est indéfini ou trompeur quand P_fwd est proche de zéro.
- Fixer alpha à partir de la tolérance réellement documentée, du réseau d'adaptation et des essais ; le VSWR 3:1 proposé auparavant n'est pas adopté comme valeur par défaut. Le Tomco BT00100-AlphaS-CW a ses propres foldback/shutdown auto-réinitialisables selon sa fiche : lire ses sorties de défaut/réflexion si accessibles, sans substituer ces protections au latch externe.
- Positionnement à concevoir avec le réseau d'adaptation : un coupleur côté ampli avant une adaptation LC ne voit pas nécessairement le même VSWR que le transducteur. Pour surveiller transducteur et protéger l'ampli, étudier des points de mesure des deux côtés du réseau ou une architecture validée équivalente. Vérifier bande 200 kHz–2 MHz, directivité réelle, puissance, facteur de couplage et étalonnage du pick-off ; aucune référence suggérée dans le brief n'est encore approuvée.
- Réaction : comparateur analogique rapide vers latch et GATE/BLANK ; relais série en deuxième coupure. Mesurer latence totale, énergie réfléchie pendant la coupure et robustesse aux faux déclenchements/réflexions transitoires.
- Essais : charges adaptées, VSWR progressif, circuit ouvert/court-circuit via montage de test protégé, défaut de capteur, saturation, variation fréquence/puissance et réseau d'adaptation.

### 4. Arrêt d'urgence physique

- Exigence : boucle NC surveillée en permanence ; câble rompu, connecteur débranché, contact E-stop actionné ou alimentation de surveillance perdue entraînent l'état inhibé. Réarmement uniquement par action manuelle locale après disparition du défaut ; aucun réarmement logiciel ou automatique.
- Actionner au minimum l'entrée GATE/BLANK validée de l'amplificateur et une seconde voie de coupure indépendante appropriée (relais RF NO côté sortie). La coupure de l'alimentation du driver de switch seule ne suffit que si l'état désalimenté du switch est prouvé bloquant sur toute la bande et à toute puissance.
- E-stop et latch doivent rester indépendants du PC/USB et des tâches MCU. Dimensionner boucle, isolation, contacts, alimentation, test périodique, rebond et diagnostic de coupure ouverte/court-circuitée.
- Vérification : action en émission au pire cas, circuit ouvert/fil coupé, perte alimentation et réarmement ; confirmer interdiction de reprise spontanée.

### Conditions transversales de validation

- Établir une matrice exigences → mécanisme matériel → méthode de test → résultat consigné, avec seuils, tolérances et critères d'acceptation mesurables.
- Définir la cible temporelle (départ de mesure, point de mesure, seuil RF résiduel) puis mesurer au scope/sonde RF les délais comparateur, latch, GATE, relais et extinction sur chaque fréquence utile et état de charge.
- Tester les défauts uniques et combinaisons plausibles : perte secteur/rails, MCU bloqué, DAC/SPI erroné, ADC saturé, capteur/câble coupé ou court-circuité, comparateur figé, relais soudé, GATE débranché, watchdog/horloge stoppé. La défaillance doit conduire à RF inhibée ou à une autre barrière indépendante vérifiée.
- Le respect de seuils électriques ne démontre pas à lui seul les niveaux acoustiques ou le risque thermique in situ ; corréler par hydrophone/calibration et modèle du sujet/protocole. Ne pas présenter le boîtier comme dispositif médical conforme sans revue réglementaire et institutionnelle applicable.

### Correction de l'interprétation de la guideline

- ITRUSST 2025 : consensus d'experts sur des niveaux de risque biophysique non significatif sous hypothèses précises ; l'article précise qu'il ne fournit pas des « limites de sécurité » universelles et ne remplace pas évaluation éthique/réglementaire.
- La fenêtre ≤30 s concerne le moyennage de W0 dans ce cadre, pas une règle générale de duty cycle maximal. Toute consigne de duty cycle doit être dérivée du protocole et des mesures/simulations thermiques.
- Sources : [consensus ITRUSST 2025, texte intégral](https://pmc.ncbi.nlm.nih.gov/articles/PMC12644226/) ; [consensus ITRUSST sur le reporting des paramètres, 2024](https://pmc.ncbi.nlm.nih.gov/articles/PMC12436198/).

## Réflexions provoquées par la coupure : stratégie de protection

- 2026-10-06 : traiter séparément (a) la coupure de commande RF/GATE et (b) l'ouverture physique du relais RF. L'ouverture d'un relais sur une ligne encore alimentée peut présenter une charge ouverte et créer une réflexion complète ; ne jamais utiliser le relais comme première coupure.
- Séquence visée en défaut : latch matériel → GATE/BLANK de l'amplificateur (et inhibition AWG) → attendre/mesurer la disparition RF sous un délai maximal validé → ensuite seulement ouvrir le relais série RF. Si la RF ne tombe pas, conserver la voie de coupure secondaire et verrouiller le défaut ; définir une stratégie de protection compatible avec la sécurité des personnes.
- Une désadaptation externe (câble débranché, transducteur ou réseau d'accord défaillant) peut renvoyer une onde avant que l'interlock réagisse. La protection intrinsèque Tomco constitue une première barrière documentée : la fiche indique VSWR 2:1 toléré à puissance nominale, foldback au-delà et arrêt auto-réinitialisable sur transitoire de réflexion rapide. Lire son statut/défaut et verrouiller l'autorisation externe après tout défaut.
- Option passive la plus efficace à étudier : isolateur/circulateur de puissance entre ampli et charge, avec port d'isolement terminé par une charge 50 ohms dissipative. Il protège des retours même avant la réaction électronique, mais doit être spécifié sur 200 kHz–2 MHz, pleine puissance, puissance réfléchie et régime impulsionnel ; aucun modèle conforme n'est identifié pour l'instant.
- Option de repli : atténuateur résistif haute puissance correctement dimensionné. Il améliore le retour vu par l'ampli, au prix d'une forte perte de puissance et de chaleur ; par exemple un pad 6 dB dissipe environ 75 W sur 100 W incidents et doit lui-même tolérer l'onde réfléchie. À étudier avec bilan thermique et spécification CW/crête, pas à intégrer par défaut.
- Ne pas compter sur un clamp à diodes/limiteur RF générique pour une sortie de 100 W sans spécification explicite de puissance, énergie, fréquence et état de panne.
- Essais dédiés : charge adaptée, variation d'impédance rapide, perte de charge et défaut réseau d'accord sur banc protégé ; mesurer onde incidente/réfléchie côté ampli, tension/courant de sortie, latence GATE et extinction ; confirmer que le relais ne s'ouvre qu'après extinction vérifiée. Confirmer auprès de Tomco la méthode d'essai et les limites de désadaptation de l'ampli concerné.

## Faisabilité d'un circulateur fait maison

- 2026-10-06 : faisable comme projet de recherche RF sur mesure en principe, mais pas comme simple sous-circuit PCB. Un circulateur ferrite doit obtenir un comportement non réciproque, être polarisé magnétiquement et adapté sur la bande ; un transformateur ou coupleur ferrite ordinaire est réciproque et ne suffit pas à lui seul.
- Contraintes réunies ici : 200 kHz–2 MHz (octave très large, 10:1), 50 ohms, jusqu'à 100 W CW/impulsionnel et puissance réfléchie à absorber. Il faut concevoir le composant magnétique, ses réseaux d'adaptation, les connecteurs, la dissipation de la charge, puis mesurer S-paramètres/isolation et comportement à pleine puissance sur toute la bande. Les gammes commerciales examinées sont très au-dessus de cette bande (MCLI liste des éléments lumped à partir de 80 MHz).
- Recommandation de révision : ne pas intégrer un circulateur maison dans la première version du PCB d'interlock. Si cette voie est poursuivie, faire d'abord un prototype passif dans un boîtier RF distinct et une campagne de caractérisation avec charges de test et limite de puissance. Garder comme voie plus directe le respect des limites de désadaptation et protections internes documentées par Tomco, l'interlock matériel mémorisé, et une séquence GATE d'abord / relais après extinction vérifiée. Étudier un pad résistif de puissance si les pertes sont acceptables.

## Préférence de conception

- 2026-10-06 : l'utilisateur veut viser une conception qualitative dès la première fabrication et éviter les itérations répétées de PCB.
- Conséquence de conception : réduire le risque avant fabrication par cahier des charges chiffré, composants disponibles avec fiche couvrant fréquence/puissance, simulation et revue du schéma, vérification d'interface avec le Tomco, règles de routage et revue KiCad. Réserver la carte au contrôle/interlock et aux prises d'échantillonnage adaptées ; traiter tout réseau passif haute puissance comme un sous-ensemble spécifié et validé avant gel de la carte.
- Préparer dès la conception un protocole d'acceptation du premier PCB sur banc (dummy load, limitation de puissance, instrumentation et critères d'arrêt), puis corriger uniquement si les mesures ou une non-conformité révèlent un défaut réel. Une validation sur banc reste nécessaire avant utilisation avec le transducteur.
- Le circulateur maison n'est pas présumé dans la version initiale. Si l'utilisateur le maintient comme exigence, établir d'abord un contact/une étude de faisabilité RF dédiée ou un fournisseur capable de garantir les spécifications demandées avant de geler le PCB.
- Complément de recherche 2026-10-06 : aucune offre trouvée qui spécifie un circulateur de puissance couvrant 200 kHz–2 MHz. McManus Microwave annonce des conceptions sur mesure à partir de 20 MHz ; une fiche commerciale SolutionRF identifiée commence à 30–40 MHz (100 W). Cela confirme que la réponse est « aucun modèle standard trouvé pour notre bande », et non « aucun circulateur n'existe sous 380 MHz » ni « impossible physiquement ». Une demande de faisabilité custom à un fabricant RF reste possible, mais doit fournir une garantie et des essais sur 0.2–2 MHz, 100 W CW et pleine puissance inverse.

## Autres technologies pour isoler la réflexion

- 2026-10-06 : les circulateurs sans ferrite existent surtout comme prototypes actifs/quasi-circulateurs, avec non-réciprocité créée par amplification/annulation active, commutation ou modulation temporelle. La littérature les vise généralement comme interfaces d'antenne/intégration RF ; elle ne démontre pas une capacité 100 W CW et protection fail-safe dans notre bande. Ils demanderaient une électronique de puissance RF, alimentation, linéarité, dissipation et état sûr à la panne ; ne pas les traiter comme substituts prêts à l'emploi.
- Piste non-circulateur plus réaliste : réseau de commutation RF haute puissance qui transfère l'ampli vers une charge fictive 50 ohms avant/après inhibition selon une séquence vérifiée, ou pad résistif haute puissance. Le réseau de commutation ne doit jamais traverser une condition ouverte en charge sous RF ; caractériser les états transitoires et les défauts de commande.
- L'architecture version 1 reste à baser sur protections internes Tomco documentées, lecture du retour de réflexion/défaut si accessible, latch externe, inhibition GATE/Blanking et coupure série après extinction. Les options actives ne seront retenues qu'avec une spécification de puissance inverse, réponse, linéarité et comportement en panne vérifiables.
- Source d'état de l'art : [revue des circulateurs actifs/quasi-circulateurs (2024)](https://onlinelibrary.wiley.com/doi/abs/10.1002/eng2.12898) ; [revue technique (2020)](https://www.jos.ac.cn/article/doi/10.1088/1674-4926/41/11/111406?pageType=en).

## Exploration concrète : commutation RF vers charge résistive (2026-10-06)

### Résultat et limite physique

Une commutation sur défaut peut remplacer la charge vue par l'amplificateur, mais ne sépare pas en permanence les ondes incidente et réfléchie. Un SPDT avec commun côté ampli dirige la puissance produite ensuite vers la charge choisie ; il ne détourne pas automatiquement la première réflexion ni l'énergie stockée du côté transducteur déconnecté. Ne pas le présenter comme un isolateur/circulateur.

La piste la mieux documentée trouvée est une commutation électromécanique coaxiale de transfert en deuxième barrière, après inhibition GATE/BLANK et inhibition indépendante de l'entrée RF. Elle ne répond pas à la cible sub-microseconde et ne protège pas à elle seule l'ampli durant le délai de détection.

### Candidat de transfert commercial

- Dow-Key 412-2X01, référence selon tension de bobine : 412-2201 (12 V), 412-2801 (24 V), 412-2301 (28 V). Connecteurs N femelles, transfert quatre ports, retour mécanique à l'état par défaut (failsafe).
- Fiche primaire : https://www.mpgdover.com/content/dam/mpg/documents/datasheets/switches/412-2X01_K.pdf ; famille actuellement publiée : https://www.mpgdover.com/en/products-and-solutions/switches/high-power-coaxial-switches/dpdt-high-power-coaxial-switches/dpdt-high-power-coaxial-switches-412-series.html
- Spécifications du groupe DC–1 GHz : 600 W CW max, VSWR 1.15:1 max, perte 0.15 dB max ; puissance spécifiée à +40 °C, niveau de la mer, charge adaptée VSWR 1:1. Temps de transfert 20 ms max. Les contacts sont break-before-make : un intervalle de circuit ouvert existe pendant la transition.
- La tenue CW en état établi ne prouve pas la capacité de commutation sous 100–120 W ni sous onde réfléchie. Vérifier avec le fabricant hot-switching, surtension, courant, charge ouverte/court-circuit, rebond, durée de vie et disponibilité de contacts de position. Aucune commande/achat effectué, référence non approuvée.
- Attention : la fiche 412-6X0132 porte des libellés de failsafe et de pulse-latching contradictoires ; ne pas sélectionner cette variante sans clarification écrite.

### Charges trouvées

- Bird 150-CT-FN : charge externe 50 ohms 150 W à refroidissement par conduction ; la série couvre notre bande. Elle exige une intégration thermique sur dissipateur adaptée à sa fiche, les 150 W ne sont pas présumés dissipables sur PCB ou en air libre. Source : https://birdrf.com/rf-equipment/loads/150w-series
- Bird 8135 : charge 50 ohms 150 W continus, DC–4 GHz, refroidissement à huile autonome ; exemple documenté pour banc, encombrement 243 x 102 x 164 mm et masse 2.7 kg. Source : https://birdrf.com/rf-equipment/loads/150w-series/8135
- Fixer le dimensionnement à partir du maximum réel du Tomco (fiche : sortie limitée approximativement à 120 W), température, refroidissement et durée de panne. Une charge de l'ampli doit pouvoir absorber la puissance totale produite après dérivation, pas seulement un pourcentage de puissance réfléchie. Prévoir contrôle de température et interlock de charge indisponible/surchauffée.

### Topologie envisagée, non validée

Un transfert quatre ports permet deux états à vérifier sur le schéma constructeur :
- émission autorisée : ampli relié au réseau d'adaptation/transducteur ; les deux ports de charge sont reliés entre eux ;
- état désarmé : ampli relié à une charge A, réseau d'adaptation/transducteur relié à une charge B.

La charge B maintient une terminaison du côté isolé une fois le transfert terminé ; le relais lent ne garantit pas la capture du ring-down initial. L'effet d'une terminaison 50 ohms côté réseau d'adaptation sur le transducteur doit être calculé/mesuré. Une seule charge et un SPDT peuvent suffire à maintenir une charge adaptée côté ampli après arrêt, mais laissent l'autre côté non terminé.

### Séquence et cas de panne à résoudre avant choix

- défaut : latch matériel, GATE bas et suppression indépendante du drive RF ; contrôle de disparition RF côté ampli et côté réseau ; transfert mécanique après extinction vérifiée ; défaut maintenu jusqu'à réarmement manuel.
- armement : garder RF inhibée pendant transfert vers transducteur ; vérifier position/stabilisation des contacts et consignes ; autoriser RF ensuite.
- perte d'alimentation : GATE doit devenir inhibé avant le mouvement du relais qui revient par ressort ; dimensionner ordre des temps et maintien d'énergie du séquenceur si nécessaire.
- si la RF ne s'éteint pas : une commutation sous puissance ne peut être créditée comme barrière tant que sa tenue n'est pas garantie. Une deuxième coupure du drive limite le risque de GATE en panne ; il reste à définir le cas d'un défaut interne de l'amplificateur.

### Pistes semi-conducteurs examinées

- Tagore TS8023N : 100 W CW, bande publiée 30 MHz–5 GHz, commutation 12 microsecondes ; exclu comme choix documenté pour 200 kHz–2 MHz. Source : https://tagoretech.com/ts8023n/
- Skyworks SKY12212-478LF : 100 W PIN, caractéristiques à partir de 50 MHz ; aucune garantie dans notre bande. Source : https://www.skyworksinc.com/-/media/skyworks/documents/products/1701-1800/sky12212_478lf_202368e.pdf
- Un absorptive switch avec une terminaison interne n'implique pas que cette terminaison peut dissiper 100 W : vérifier séparément chaque port et chaque état. Un modèle marqué DC doit aussi avoir une tenue de puissance spécifiée à basse fréquence.

### Correction de grandeur électrique

Pour 100 W sinusoidaux sur une charge adaptée de 50 ohms : V_rms = sqrt(P*R) = 70.7 V, V_peak = 100 V, I_rms = 1.41 A. Pour 120 W : V_peak = 109.5 V. Une onde totalement réfléchie peut, suivant phase/position, doubler la tension de l'onde incidente (environ 219 V_peak pour 120 W incidents), avant effets de protection et hors amplification résonante de l'adaptation. La ligne du CSV initial donnant 100 V RMS pour 100 W sous 50 ohms est incorrecte ; document original conservé.

Conclusion provisoire : candidat sérieux pour dérivation et isolation après extinction RF, pas solution autonome aux toutes premières réflexions ni commutateur ultra-rapide. La protection transitoire initiale reste à justifier avec Tomco ou avec une autre barrière spécifiée.

## Exigence de dimensionnement adoptée — pire cas (2026-10-06)

Cette décision prévaut sur les propositions antérieures qui créditaient les sécurités internes de l'amplificateur.

- Demande utilisateur : dimensionner la protection externe pour la puissance maximale de l'ampli, et ne pas dépendre de ses sécurités internes.
- Base provisoire : 120 W incidents en continu dans la ligne nominale 50 ohms. La fiche DS006697C du BT00100-AlphaS-CW indique une sortie limitée à environ 120 W ; cette indication approximative n'est pas une borne maximale garantie. Confirmer la limite réelle et ses tolérances avant de figer les composants.
- Cas de réflexion : coefficient de réflexion en module égal à 1 (100 % de puissance réfléchie), toute phase de charge, charge ouverte ou court-circuitée. La puissance inverse est alors jusqu'à 120 W à cette base ; les tensions/courants résultent de la superposition des ondes, et non d'une simple charge résistive dissipant 240 W.
- À 120 W incidents sur 50 ohms : tension incidente 77.46 V RMS / 109.54 V crête, courant incident 1.55 A RMS / 2.19 A crête. Les maxima locaux théoriques sous réflexion complète atteignent 219.09 V crête pour la tension ou 4.38 A crête pour le courant, selon phase et position. Ajouter marges et surtensions transitoires ; le réseau résonant d'adaptation peut créer des contraintes supplémentaires.
- La charge de dérivation côté ampli doit pouvoir dissiper la puissance totale continue, et pas seulement une fraction de réflexion. Choisir sa puissance admissible avec marge, refroidissement et température ambiante réellement prévus ; aucune référence de charge n'est figée.
- L'entrée GATE/BLANK reste un actionneur commandable, mais sa réussite et les protections Tomco ne sont pas créditées comme seules barrières contre les retours. Un relais lent de transfert ne satisfait pas la protection initiale contre une réflexion soudaine ; la protection externe permanente/rapide reste à concevoir et valider.
- Source de la base provisoire : https://www.tomco.com.au/assets/standard_cw/DS006697C.pdf

## Protection permanente par atténuateur — chiffrage préliminaire (2026-10-06)

Une réduction passive permanente des retours est possible avec un atténuateur résistif 50 ohms bidirectionnel de puissance. En modèle idéal adapté, pour une puissance incidente fixée à 120 W et une charge totalement réfléchissante après le pad : P_retour_ampli = 120 * 10^(-2*A_dB/10). À charge adaptée : P_utile = 120 * 10^(-A_dB/10).

- 3 dB : environ 60 W utiles à charge adaptée ; 30 W reviennent côté ampli en réflexion complète.
- 6 dB : environ 30 W utiles ; 7.6 W reviennent côté ampli.
- 10 dB : environ 12 W utiles ; 1.2 W reviennent côté ampli.

Pour 6 dB, le pad dissipe environ 90 W sur charge adaptée et 112 W sous réflexion complète (modèle idéal, hors défauts et ré-réflexions de la source). Les résistances et le montage doivent être qualifiés individuellement pour chaque phase de réflexion : la puissance et la tension ne se répartissent pas comme en charge adaptée. Ne pas prendre un atténuateur 100 W unidirectionnel uniquement sur son étiquette ; vérifier puissance incidente/inverse, tenue ouverte/court-circuit, refroidissement, température, tolérance, adaptation et état en panne.

Architecture candidate : ampli → pad permanent → coupleur de surveillance → réseau d'adaptation/transducteur ; défaut vers latch puis suppression indépendante du drive RF, inhibition ampli, puis transfert secondaire vers charges. Cette architecture réduit le retour dès son arrivée ; la coupure limite la durée du défaut. Elle laisse un retour résiduel : définir/justifier une tolérance intrinsèque de l'ampli ou obtenir une isolation qualifiée. Aucun pad choisi définitivement ; puissance utile requise et perte acceptable à fixer.

Source primaire sur l'amélioration de l'adaptation par pads : https://www.minicircuits.com/appdoc/AN70-001.html

## Priorité utilisateur et architecture cible corrigée (2026-10-06)

Cette décision prévaut sur la proposition d'atténuateur permanent comme solution principale. L'utilisateur refuse une perte permanente qui limite la puissance disponible. Priorité : protection du patient d'abord, protection de l'amplificateur ensuite.

Fonction recherchée : disjonction RF active sur défaut, indépendamment du PC et des protections internes Tomco, avec dérivation de puissance vers charges résistives. Architecture cible à dimensionner, aucun composant de commutation rapide validé :

- État normal autorisé : voie RF faible perte entre ampli et réseau d'adaptation/transducteur.
- Détection matérielle → défaut mémorisé → blocage rapide de la voie patient par commutation électronique bidirectionnelle haute puissance.
- Après commutation : sortie ampli reliée à une charge A 50 ohms pouvant absorber le maximum continu ; côté adaptation/transducteur relié si approprié à une charge B d'amortissement dimensionnée sur son impédance et l'énergie stockée. La charge B n'est pas présumée 50 ohms directement aux bornes du piezo.
- Commandes de suppression du drive AWG et GATE/BLANK simultanées en complément, sans supposer leur succès pour créditer l'isolement patient. Coupure mécanique secondaire après extinction comme barrière distincte, pas comme coupure rapide.
- Toute transition doit être évaluée : fermeture de deux branches, intervalle ouvert, surtensions, charge en court-circuit, source toujours active, réseau d'adaptation résonant et énergie résiduelle. La première onde réfléchie peut atteindre l'ampli avant la détection ; la priorité patient ne doit pas dépendre de la survie d'un commutateur à ce transitoire. Dimensionner sa tenue électrique/thermique et ses modes de panne.
- Séparer critères de coupure électrique (défaut → RF aux bornes de la voie patient) et extinction acoustique/ring-down du transducteur. Le délai total inférieur à 1 microseconde reste une cible à démontrer, pas une performance acquise ; à 200 kHz, période RF = 5 microsecondes.
- Une voie qui peut se souder/court-circuiter ne constitue pas à elle seule une protection patient : identifier une seconde barrière indépendante, diagnostic des états/charges et essai d'arrêt avant armement ; architecture de redondance à définir lors de l'analyse des défauts.

État des composants : les références déjà trouvées ne valident pas cette fonction rapide dans notre bande. Dow-Key 412 est mécanique 20 ms et break-before-make ; TS8023N est publié 30 MHz–5 GHz et 12 microsecondes. La réalisation électronique 200 kHz–2 MHz / 120 W sous toute phase de réflexion reste une conception spécifique à étudier (commutateurs bidirectionnels haute tension, drivers, réseaux dissipatifs et protections), avant gel du PCB.

## Piste documentée de disjonction électronique rapide — 2026-10-06

Les sources primaires suivantes apportent une base concrète, sans constituer une qualification de notre montage tFUS :

- Nacher et al., A fast MOSFET rf switch for low-field NMR and MRI, JMR 310 (2020), DOI 10.1016/j.jmr.2019.106638 : interrupteurs RF bidirectionnels à MOSFETs tête-bêche, sources communes, alimentation/commande flottantes isolées, commutation sub-microseconde jusqu'à quelques centaines de kHz. L'article ne démontre pas notre cas 2 MHz/120 W CW. Source : https://www.sciencedirect.com/science/article/pii/S1090780719302770
- Schildknecht et al., ISMRM 2021 n°1407 : commutation GaN T/R à 128 MHz en moins de 100 ns, essais 1000 W crête / 50 W moyens. Circuit accordé à quart d'onde équivalent, non transposable directement en large bande 200 kHz–2 MHz ni preuve de tenue 120 W CW. Source : https://cds.ismrm.org/protected/21MProceedings/PDFfiles/1407.html

### Composants de puissance à évaluer

- Renesas TP65B110HRU : transistor bidirectionnel normalement bloqué, 650 V dans les deux directions, deux grilles, résistance ON totale typique 110 milliohms (max 140 milliohms aux conditions spécifiées), commande de grille conventionnelle recommandée 9 V, 24 A continus à boîtier 25 °C. Commercialisé en 2026. Source produit : https://www.renesas.com/en/products/tp65b110hru ; fiche : https://www.renesas.com/en/document/dst/tp65b110hru-datasheet
- La fiche Renesas donne des temps typiques à 400 V/5 A et résistances de grille spécifiées : retard ON 23.5 ns, montée 2.6 ns, retard OFF 19.2 ns, descente 15.4 ns. Ce sont des valeurs de test d'un composant, pas des maxima garantis de délai du boîtier complet ni une qualification RF 2 MHz.
- Capacité de sortie typique environ 63–65 pF à 400 V et 1 MHz, fortement dépendante de tension/état. Ne pas réutiliser cette valeur fixe sur une RF bipolaire traversant zéro ; exploiter les modèles/courbes et inclure PCB, drivers, alimentations flottantes et clamps.
- Infineon IGLT65R055B2 : GaN bidirectionnel 650 V, résistance totale typique 55 milliohms, normalement bloqué, double grille avec technologie GIT et contrôle de substrat. Nécessite le driver recommandé pour cette technologie ; ne pas le relier directement à un driver MOSFET conventionnel sans respecter la note fabricant. Source : https://www.infineon.com/part/IGLT65R055B2 ; guide : https://www.infineon.com/assets/row/public/documents/24/44/infineon-demo-ac-zvs-hvbds-usermanual-en.pdf
- Ces produits sont des transistors de conversion de puissance ; aucune isolation RF en dB, tenue en commutation de notre charge piézo ni fonction de sécurité patient n'est annoncée. Candidats seulement, non approuvés.

### Architecture fonctionnelle de départ

1. Branche de passage avec deux barrières électroniques bidirectionnelles en série, commandées pour pouvoir couper la voie transducteur même si un interrupteur reste en court-circuit. La redondance réelle doit inclure indépendance de commande, détection et maîtrise des modes communs ; deux transistors sur une même commande ne suffisent pas à établir cette indépendance.
2. Branche commutable de dérivation côté ampli vers charge A externe 50 ohms, prévue pour absorber au moins le maximum continu avec marge et refroidissement. Charge surveillée (température/disponibilité) et circuit de contrôle non dépendant du PC.
3. Branche d'amortissement côté adaptation/transducteur, à dimensionner avec impédance et énergie stockée réelles. Une charge de 50 ohms n'est pas imposée directement sur le piezo.
4. Comparateurs et timers matériels → latch → drivers rapides flottants → coupure des barrières série et activation contrôlée des charges. Suppression de l'entrée RF indépendamment de GATE comme barrière complémentaire.
5. Pendant la transition, un réseau transitoire dimensionné (clamp/amortissement) doit maîtriser tension, courant et énergie. L'ordre des commandes, le temps mort et un éventuel chevauchement sont à calculer/simuler ; ni une ouverture temporaire ni la mise en parallèle des branches n'est présumée sûre sous toute charge.

### Driver et pertes : éléments quantifiés

- TI UCC21520, candidat pour technologie de grille compatible : driver isolé à deux sorties, 4 A source / 6 A sink. La fiche actuelle révision F indique 33 ns typiques de propagation ; ne pas reprendre l'ancienne annonce de 19 ns comme valeur actuelle garantie. Alimentations secondaires flottantes dédiées nécessaires, dont capacités d'isolation et comportement hors tension sont à considérer. Source : https://www.ti.com/lit/ds/symlink/ucc21520.pdf
- Estimation de conduction à 120 W sur 50 ohms : I_rms² = 2.4 A². Deux dispositifs de 110 milliohms en série dissiperaient environ 0.53 W à résistance DC typique et température de référence. Ce chiffrage préliminaire exclut pertes RF, effets de température, capacités, harmoniques et drivers ; il démontre une possibilité de faibles pertes, pas une spécification de carte.

### Ce qui conditionne le choix définitif

- Séparer temps de commutation après ordre valide, délai de détection du phénomène physique et extinction acoustique. À 200 kHz la période est de 5 microsecondes ; une détection d'enveloppe/puissance peut attendre une partie du cycle. Une commande suivie d'une coupure électrique sub-microseconde est une cible plausible à étudier, sans garantie générale défaut physique → absence acoustique en moins de 1 microseconde.
- Évaluer par modèles la transmission ON, les harmoniques, les pertes et la fuite OFF de 200 kHz à 2 MHz. La capacité parasite rend un transistor OFF perméable à la RF ; prévoir une topologie série/shunt et un amortissement côté patient si nécessaires. Fixer un seuil résiduel électrique/acoustique mesurable.
- Évaluer transfert sous toute phase, charge ouverte/court-circuitée, réseau LC résonant, ampli toujours en émission, puis perte des alimentations de drivers. Les transistors normalement bloqués isolent la voie mais ne garantissent pas que la branche charge restera ON hors tension ; définir maintien d'énergie/état par défaut et suppression indépendante du drive.
- Documenter charge équivalente du transducteur/adaptation, câble, inductances et capacités parasites avant de figer la protection transitoire. Aucune commande de composants ni modification KiCad effectuée à ce stade.

## Présentation des schémas — 2026-10-07
Préférence utilisateur : schémas en anglais, limites de Safety1/Safety2 explicites, ports nommés, flèches source-destination et canaux de composants dessinés séparément. Nouvelle vue : documentation/schemas/pipeline-securite.html (8 pages, SVG + PNG en-01 à en-08). Les ports nommés identiquement représentent le même signal entre pages. La détection commune est explicitement montrée : deux latches et deux switches ne constituent pas à eux seuls une architecture indépendante validée. Les fichiers sont fonctionnels, non des schémas électriques de fabrication. Aucun changement KiCad.

## Material / integration split — 2026-10-07
Active files: materiel.xlsx (hardware selection constraints only), materiel.csv (matching plain-text export), integration.xlsx (connections, PCB layout, hardware behavior and verification). All active spreadsheet content is in English. One requirement per row; columns A–C vertically merged per component/subsystem in XLSX. Previous TODO files archived in documentation/archive. Use hardware/tools/split_material_integration.mjs for subsequent updates; older TODO builders are superseded.

## Shared manual ceilings / two-stage trips — 2026-10-07
User decision: two physical knobs, BURST POWER LIMIT and AVERAGE POWER LIMIT, each with two electrically separate tracks on one shaft. Track A controls Safety1; track B controls Safety2. Four tracks total, separate local references/returns, guards and fixed absolute ceilings. Mechanical sharing remains a common-cause dependency.

Safety1 now includes input RF sampling, power detection, burst and average comparators, a local fault latch and priority cutoff logic. Its thresholds map output watts to input power using a validated worst-case amplifier power-gain bound, with calibration/error margins. S1_FAULT also enters the Safety2 fault OR and triggers downstream stop/diversion. Safety2 monitors actual forward output power; burst-power and average-power limits are distinct from peak-voltage, burst-duration and duty limits. PC settings can only reduce manual ceilings. No variable attenuator added to the baseline.

## Hierarchical HTML explorer — 2026-10-07
User preference: replace the flat diagram tabs with System → Safety1/Safety2 → internal circuit → component details. The existing pipeline-securite.html now provides clickable SVG components, breadcrumbs, Back, shared-knob navigation and embedded hardware requirements from the active workbooks. Old #page-N links redirect to the corresponding hierarchical view. No electrical architecture or spreadsheet requirements changed in this UI revision. Regeneration uses hardware/tools/draw_pipeline_en.py with hardware/tools/build_safety_explorer.py and hardware/tools/safety_explorer.html; the explorer requires no server or network access. Browser checks covered stage/component navigation, local shutdown, channel-specific detector requirements, Back, breadcrumbs and old links.

## Cost constraint — 2026-10-07

Market review recorded in documentation/rf-safety-market-alternatives.md: commercial protection controllers, low-power RF modules, high-power switches and integrated ultrasound drives exist. No reviewed product demonstrates all proposed requirements simultaneously at 200 kHz–2 MHz and provisional 120 W CW. Main procurement alternatives: hybrid purchased/custom interface, outsourced full-band RF output stage, conditional Tagore 1–2 MHz stage, or replacement with integrated ultrasound equipment. Listed component prices are not complete-system quotations. No architecture or workbook requirement changed; manufacturer confirmation and fault testing remain necessary before selection.
User requires Safety1 + Safety2 boards to cost less than USD 1,000; USD 1,500 is an exceptional absolute ceiling, not a design target. Scope of the clarification excludes the purchased RF coupler, power loads, enclosure and connectors. Aim materially below USD 1,000; initial planning envelope USD 250–450 for board electronics and USD 100–200 for PCB/assembly, subject to a priced BOM and fabrication quotes. Allow additional purchasing contingency; engineering, calibration and validation are separate.

Cost reduction priorities: board-level parts instead of evaluation modules; MCU internal ADC where the error budget permits; one multi-channel DAC package for the three existing settings; multi-channel comparators within the required timing/accuracy budget; standard floating bias modules before considering custom multi-output power supplies. Keep both patient switches, both dump/damping branches, local manual ceilings and knob diagnostics, hardware emergency stop, fault latches, fast analog trips, burst/duty protection and power-loss response. No protection or current schematic requirement removed in this cost review. The previous whole-system estimate was a coarse allowance, not a priced BOM for the boards.

Hardware selection constraints and connection/calibration/routing requirements remain in separate English workbooks, one requirement per row with merged identifying columns. materiel.xlsx was open/locked: the new hardware workbook is materiel-updated.xlsx; integration.xlsx and materiel.csv were updated directly. Prior files were copied to documentation/archive before writing. Functional drawing viewer now has 11 pages including shared knobs, local Safety1 shutdown and separate PC/readback channels. These are functional plans; timing, thresholds and fault energy still require validation before manufacturing. KiCad files were not changed.

## Décision — mesure directionnelle intégrée (2026-10-07)

L’utilisateur choisit le prélèvement tension/courant intégré pour SAFETY2 à la place du coupleur industriel coûteux. Cette décision prévaut sur les propositions d’achat de coupleur précédentes. La fonction de mesure incidente/réfléchie est conservée : échantillons RF de tension et courant au même plan de référence, combinaison calibrée somme/différence avant détection. Une mesure de tension seule ne suffit pas.

Budget de prélèvement : provision 50–150 EUR HT hors conception/étalonnage. Les détecteurs et le conditionnement restent comptés dans la ligne de mesure existante, sans doublon. Budget matériel et PCB nus révisé : SAFETY2 1 330–2 560 EUR HT, ensemble 1 825–3 470 EUR HT avant réserve. Avec 30 % : ensemble environ 2 400–4 500 EUR HT ; chiffre de présentation 3 500 EUR HT. Voir documentation/estimation_prix_safety_2026-10-07.md.

À dimensionner et valider : transformateur/noyau et saturation à 200 kHz, prélèvement tension HT, équilibrage amplitude/phase, directivité, pertes, dérive, réponse aux bursts, charges adaptée/ouverte/court-circuitée/réactive et tenue au pire cas. Aucune performance de sécurité n’est acquise par cette décision. Nomenclatures matériel/intégration actualisées ; les dessins fonctionnels antérieurs portant « Directional coupler » représentent désormais cette fonction à implémenter en V/I et devront être détaillés lors de la conception. Aucun changement KiCad.


## Décision courante — SAFETY1 simplifié et plans SAFETY2 (2026-10-07)

Cette décision utilisateur prévaut sur les exigences antérieures de puissance locale dans SAFETY1. Retirer de SAFETY1 le prélèvement RF, le détecteur, les comparateurs burst/moyenne, le filtre de puissance moyenne et les seuils calibrés selon le gain de l'ampli. SAFETY2 assure toutes les mesures et décisions de protection RF de puissance et retire RF_ENABLE à SAFETY1 lorsqu'il déclenche. SAFETY1 conserve le switch absorptif, sa commande et les interlocks de potentiomètre/armement/alimentation. S1_FAULT désigne uniquement un défaut d'interlock/rail.

Clarification utilisateur : une position précise d'armement du potentiomètre est également obligatoire. Valeur, fenêtre/tolérance et potentiomètre(s) concerné(s) restent TBD. Les dessins expriment conservativement RF_ENABLE AND KNOB_VALID AND ARM_POSITION_OK AND S1_SUPPLY_OK AND absence de stop mémorisé. Le maintien de la position pendant l'émission ou sa vérification uniquement au réarmement reste à préciser avant conception. Perte d'autorisation bloque RF ; retour à un état valide seul ne doit pas redémarrer l'émission.

Conséquence d'architecture : deux points de coupure RF, mais une détection de puissance centralisée dans SAFETY2 ; ne plus présenter SAFETY1 comme une protection de puissance indépendante. Les fonctions de coupure PS1/PS2, dérivation A/B, comparateurs, timers et mémoire de défaut SAFETY2 sont conservées. Le prélèvement intégré V/I remplace le coupleur acheté : somme/différence RF préservant la phase avant détection. Une vue détaillée du prélèvement est ajoutée à l'explorateur.

Nomenclatures matériel/intégration et plans fonctionnels anglais régénérés. L'explorateur choisit désormais le classeur matériel le plus récent pour éviter une ancienne copie -updated. Les anciens dessins français restent historiques ; le plan actif est documentation/schemas/pipeline-securite.html. Aucun schéma électrique KiCad modifié. Budget composants provisoire : SAFETY1 cible 120 USD, SAFETY2 700 USD, matériel commun 370 USD, réserve 250 USD, ensemble 1 440 USD ; allocation à remplacer par une nomenclature chiffrée.

## Protection rapide J2 — 2026-10-23

À la demande utilisateur, ajout dans le schéma live d'une voie rapide sur J2
(prélèvement réfléchi), avec deux comparateurs de dépassement U33, buffer U32,
DAC double U36 et relecture des deux seuils via le nouveau faisceau STM32 J16.
U35 combine les défauts J1/J2 vers OV_TRIP et la coupure mémorisée existante ;
U37 exige les deux CS DAC hauts avant armement. Présence RF conservée sur J1.
34 composants ajoutés ; 206 composants antérieurs et toutes leurs connexions
hors les deux raccordements intentionnels U15/4 et U23/3 sont conservés.
Vérification de 8192 combinaisons logiques + 1032 scénarios de contrôle ; aucune
anomalie ERC ajoutée (les deux étiquettes isolées RF_FRONT/RF_BACK subsistent).
Le logger et son module HAL prennent en compte le CS du second DAC et le bit
OV2_TRIP. Le pilote U36, les acquisitions PC4/PC5 et la validation des six seuils
restent à intégrer dans l'application STM32. PCB non synchronisé et non routé
pour cet ajout ; seuil en watts, transitoires et délai d'arrêt à valider au banc.
Détail et brochage : [protection_rapide_J2.md](protection_rapide_J2.md).

## Présentation corrigée — fusion RF/DAC — 2026-10-23

Préférence utilisateur explicite : respecter la présentation existante, montrer
les fils entre composants et regrouper les passifs avec le circuit auquel ils
appartiennent ; éviter les composants isolés simplement reliés par étiquettes.
Les fonctions J2 et SEUILS DAC / REFERENCE sont fusionnées dans la feuille
existante DETECTION RAPIDE RF, désormais A3 pour préserver la lisibilité.
Découplages raccordés aux broches d'alimentation, filtres aux entrées comparateurs,
réseaux de rappel aux entrées DAC et filtres ADC aux sorties concernées.
Six pages actives. Les deux anciens fichiers sont archivés dans
`tmp/before_merge_fast_20261023/` et retirés du dossier actif.
Vérifications : 240 composants et 155 groupes de broches inchangés ; 78 UUIDs
physiques déplacés conservés ; aucune anomalie ERC ajoutée (deux préexistantes).
Les contrôles logiques J2 et armement restent passants. Aperçu :
`output/schemas/detection_rapide_rf.png` et version vectorielle `.svg`.

## Exigence arrêt sur défaut logiciel STM32 — 2026-10-23

L'utilisateur demande le blank automatique en cas de problème logiciel STM32.
Le chemin U2 watchdog externe -> WD_OK -> inhibition GATE et effacement ARMED
existe déjà, mais son timeout W (4,5–8,1 ms) et l'absence de vérification du
contenu du logiciel empêchent de promettre la couverture de tous les bugs.
Conditions de service WD après progression de toutes les tâches critiques,
défaut mémorisé, lacunes de durée/énergie indépendantes et essais consignés
 dans [defaut_logiciel_stm32.md](defaut_logiciel_stm32.md). Contrôle de connectivité
U2/R3 renforcé ; aucune modification matérielle ni firmware complet ajouté.

## Hardware autonome et valeurs tFUS — recherche du 2026-10-23

L'utilisateur précise : développement hardware uniquement pour l'instant ;
les protections hors firmware doivent être matérielles. Il demande de trouver
les paramètres dans la littérature. Recherche consignée dans
[hardware_autonome_tfus.md](hardware_autonome_tfus.md) : exemples primaires
Fomenko/Legon/Sanguinetti, consensus ITRUSST reporting et sécurité 2025.
Aucune limite RF universelle en W/J ni obligation de fenêtres 10/60 s trouvée.
Profil de banc proposé à 500 kHz, impulsions 100–500 µs, trains 500 ms et période
5 s, distinct des limites d'exposition à calculer après étalonnage/modélisation.
Compléments matériels identifiés : watchdog à fenêtre, limites indépendantes
impulsion/train/répétition, surveillance d'énergie indépendante si requise,
plafonds physiques et verrou de défaut à acquittement non logiciel. Aucun de
ces compléments n'est prétendu câblé par la note ; schéma non modifié.

## Protections autonomes — implantation du 2026-10-23

À la demande de l'utilisateur, ajout hardware avec inspiration IRM/TMS :
séparation commande / inhibition, watchdog à fenêtre TPS3430, référence REF3025
et plafonds physiques J1/J2, présence RF indépendante des DAC, limites fixes
~597 µs par impulsion et ~550,5 ms par train, budgets ON exponentiels τ=1 s /
4,7 s et verrou physique U58/SW2. Les seuils en W/J nécessitent l'étalonnage ;
J17 reste ouvert par défaut. Pas de seconde MCU, FPGA ou firmware ajouté.

Six pages conservées ; ajouts dans DETECTION RAPIDE RF et SUPERVISION /
ARMEMENT, avec prise du retour GATE en amont de R57 sur monitoring. Les passifs
associés et découplages restent proches de leurs circuits, avec fils explicites.
Feuilles agrandies A2 / A1 pour préserver les blocs existants. Sauvegarde avant
travaux : `tmp/before_autonomous_guards_20261023/`.

240 composants d'origine conservés, 92 ajouts dont 21 circuits intégrés.
Connectivité antérieure préservée sauf U22/6, désormais HW_RUN_OK. Vérifications
sur netlist : 16 402 combinaisons/séquences de défaut, comportement du verrou
à front et calcul RC nominal ; aucun nouveau défaut ERC, les deux labels
racine RF_FRONT/RF_BACK restent signalés. Aucun routage PCB ni qualification
analogique/RF/exposition réalisé. Voir
[protections_autonomes_implantation.md](protections_autonomes_implantation.md).

## Simplification hardware demandée — 2026-10-23

Version active : [simplification_hardware_20261023.md](simplification_hardware_20261023.md).
332 -> 306 composants : 48 retirés, 22 passifs ajoutés, 13 CI supprimés.
Un watchdog U43, une présence U14/U16/U46, un DAC U17 quatre voies J1/J2,
seuils bornés par réseaux résistifs et référence indépendante supervisée.
Logique regroupée dans U47/U53/U54 ; bouton RC + Schmitt. Les limites
d'impulsion/train, les deux budgets ON et le verrou physique U58 sont conservés.
La chaîne des consignes CONFIG reste distincte du permis physique de défaut.

GPIO d'observation isolés ; J5/17/18 et J16/1 réservés NC. MCP3208 CH4/CH5
suivent désormais les seuils J2. Correction ARMED -> R33 -> Q1, et découplage
SSR au 5 V. Aucun firmware ni PCB modifié. La feuille interface perd seulement
le mot WATCHDOG, le circuit étant regroupé sur SUPERVISION / ARMEMENT.

Vérifications : 4 108 cas logiques, 1 536 coins résistifs (±0,5 % effectifs,
DAC actif/flottant et GPIO forcés), circuits RMS et ADC interne préservés,
UUID/empreintes conservés, aucun défaut ERC supplémentaire (deux anciens labels
racine toujours signalés). Plafonds de calcul conditionnels à qualifier au banc.
Le timeout watchdog maximal devient 12,65 ms contre 8,1 ms anciennement ;
limite de RF continue ~597 µs conservée. Étape suivante : qualification et PCB.
Sauvegarde : `tmp/before_simplification_20261023/`.


## 23/10/2026 — Puissance moyenne analogique J1, sans durée matérielle

Retrait des limites impulsion/train et budgets ON. Ajout du lissage de puissance J1 ~10 s (8,5 s nominal estimé), DAC à plafond physique et protection hors plage. Réutilisation U51/U47/U54, maintien instantané J1/J2/watchdog/ACK. Isolement GPIO RMS via U29 et 1 kΩ. 306 → 298 composants, six feuilles, aucun firmware/PCB modifié. Voir [description active](puissance_moyenne_10s_20261023.md). Vérifications netlist/logique et ERC sans nouvelle violation ; deux erreurs antérieures restent.


## 23/10/2026 — Actualisation budget SAR

Bilan local output/budget mis à jour au schéma 298 repères (268 pièces et 30 pastilles). Estimation matière 293,52 USD dont 105,37 USD de provisions ; 312,59 USD avec Nucleo. Prix nouveaux circuits et postes RF/DAC revérifiés chez DigiKey ; autres relevés historiques du 16/10 conservés et datés. Filière DigiKey/Mouser agréée, offre directe ; agrément institutionnel non vérifié. C128 non disponible à l’unité dans les offres consultées (MOQ280), relais non figés, ruptures et empreintes préexistantes signalés. Aucun achat, aucune modification du schéma. Ancien bilan archivé dans output/budget/archive/2026-10-16/.


## 23/10/2026 — Correction : prix réels avec liens, sans estimation

À la demande explicite de l’utilisateur, le bilan mixte 293,52 USD est remplacé. Reprise complète des liens/MPN et tarifs fournisseurs au 23/10, paliers appliqués à la quantité totale pour une carte. Sous-total de 265 pièces sur 268 : 192,84 USD ; 211,91 USD avec Nucleo, hors PCB/frais. U4/U5 exacts sans devis public : non chiffrés ; variante9024 à26,58 USD réelle mais exclue. C128 : tarif Mouser35,07 USD uniquement MOQ280 (9819,60 USD), non compté comme un achat unitaire. Plus aucune provision ni ancien prix non revérifié dans les sommes. 298 repères avec lien/statut, dont30 pastilles. Données/source et sélection d’achat enregistrées, CSV par repère ajouté ; ancien bilan archivé. Aucun achat ni changement de schéma.
