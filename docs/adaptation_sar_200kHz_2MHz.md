# Adaptation du prototype SAR à 200 kHz–2 MHz

**Mise à jour du 20 octobre 2026 :** les valeurs actives des filtres sont désormais
décrites dans [dimensionnement_filtres_tfus.md](dimensionnement_filtres_tfus.md),
pour une impulsion minimale de référence de 100 µs. Ce nouveau dimensionnement
remplace les valeurs historiques ci-dessous sur les dix condensateurs concernés.
Il ne valide pas les impulsions de quelques microsecondes discutées dans cette note.

Date : 14 octobre 2026. Références des composants prises sur la capture du schéma transmise par l'utilisateur. Le fichier KiCad enregistré consulté ne contient pas encore les connexions de cette capture ; aucune modification du schéma n'a été effectuée.

## Périmètre et statut

**Précision utilisateur : tirs de l'ordre de la microseconde, sans minimum fixé.** Les valeurs proposées de filtrage restent exclusivement une base d'essai en continu ou sur tirs longs. Elles ne sont pas retenues comme mesure fidèle de la puissance pendant de tels tirs. À 200 kHz, une période vaut 5 microsecondes ; à 2 MHz, 0,5 microseconde. Un tir de 1 microseconde ne contient donc que 0,2 à 2 périodes selon la fréquence. Le nombre de cycles, la phase et la forme réelle du tir deviennent déterminants. La largeur des impulsions RF ne doit pas être confondue avec le délai de réaction demandé au système.

Le brief prévoit une porteuse électrique de 200 kHz à 2 MHz. Les deux ADL5511 restent utilisables comme candidats de détection : le fabricant annonce DC–6 GHz et fournit les équations de filtrage basse fréquence. Cela ne constitue pas une spécification de précision démontrée à 200 kHz. Les performances chiffrées de la fiche sont principalement à des fréquences beaucoup plus élevées. Les valeurs ci-dessous sont un **dimensionnement de départ pour essais**, et non une carte qualifiée ou une garantie de précision/coupure.

Hypothèses : J1/J2 reçoivent de petits signaux RF prélevés et atténués, jamais la sortie de puissance de l'amplificateur ; alimentation des détecteurs 5 V ; sortie utilisée VRMS ; VENV inutilisée. L'utilisateur indique un coupleur Pulsar à -40 dB pour une puissance de ligne de 1 W à moins de 100 W. Le modèle correspondant aux caractéristiques citées est C40-112-481/5N ; son utilisation reste conditionnée à la tenue sous désadaptation réelle. La durée minimale des tirs reste inconnue et empêche de figer le filtrage temporel.

## Valeurs qui adaptent les deux détecteurs à la fréquence

Même montage et mêmes valeurs sur les deux voies.

- **C18, C20 : 100 nF**, condensateurs série de couplage de J1/J2 à RFIN, broche 2. Leur réactance calculée à 200 kHz est 7,96 ohms. Avec les anciens 100 pF, elle serait 7,96 kohms : l'ancien couplage ne convient donc pas. 100 nF est un choix calculé pour cette bande, pas une valeur publiée par ADI pour notre montage. Vérifier la capacité effective et la réponse avec l'impédance du prélèvement réel.
- **C19, C21 : 1 nF**, FLT1, broche 3, vers GND. Coupure calculée : 15,84 kHz, inférieure à fmin/10 = 20 kHz.
- **C26, C25 : 22 nF**, FLT2, broche 16, vers VPOS (+5 V). Coupure calculée : 18,09 kHz.
- **C24, C27 : 33 nF**, FLT3, broche 1, vers VPOS (+5 V). Coupure calculée : 19,29 kHz. Les deux pôles FLT2/FLT3 ont des coupures proches. Ces filtres affectent la voie enveloppe, même si celle-ci reste inutilisée ici ; les valeurs prévoient un filtrage basse fréquence conservateur.
- **C22, C23 : 100 nF**, FLT4, broche 14, vers VPOS (+5 V). Point de départ pour une mesure RMS lissée. Coupure calculée : 3,978 kHz ; constante RC interne estimée : 40,0 microsecondes. Ce réglage mesure lentement le début et la fin des tirs courts. Il ne peut pas servir à démontrer un déclenchement en moins d'une microseconde.
- **R6, R7 : 75 ohms, 1 %, au moins 0,125 W**, entre le côté J1/J2 du condensateur de couplage et GND. Valeur d'interface fabricant à essayer, et non résistance série. Ne pas ajouter une terminaison 50 ohms en parallèle sans recalcul. L'adaptation réelle à 200 kHz–2 MHz doit être mesurée ; 75 ohms n'est pas à elle seule une preuve de terminaison exacte 50 ohms.

Choisir les condensateurs de filtre avec bonne stabilité, C0G lorsque disponible dans le boîtier retenu, sinon capacité effective vérifiée. Pour le prototype, X7R convient au découplage. Prévoir 16 V au moins sur les condensateurs des rails 5 V/3,3 V ; 25 V au moins sur le rail 12 V. Les valeurs nominales ne remplacent pas le contrôle de déclassement sous polarisation.

## Réglage de C22/C23 selon les tirs

### Proposition de séparation des filtrages

Conserver les valeurs du tableau comme configuration de banc de la voie VRMS lente : FLT1 1 nF, FLT2 22 nF, FLT3 33 nF, FLT4 100 nF, filtre de sortie ADC 1 nF. Ne pas les présenter comme une voie rapide ni comme des fenêtres thermiques de sécurité. Le filtrage FLT2/FLT3 est celui de la sortie VENV : les valeurs proposées ralentissent cette sortie et empêchent de la réutiliser telle quelle comme détecteur de tirs de quelques microsecondes.

La voie de crête/présence doit avoir son propre conditionnement et un filtre dimensionné à partir de la réponse temporelle requise et du rejet de porteuse. Ses valeurs ne sont pas encore déterminées. Prévoir des empreintes réglables pour le prototype ; ne pas proposer une petite capacité arbitraire comme solution garantie.

Pour les moyennes multiples, calculer à partir d'une mesure de puissance validée les intégrales et moyennes glissantes, en incluant les temps sans émission. Les durées de fenêtres et les limites restent liées au protocole et à la validation thermique/acoustique. Une lecture ADC accélérée ne restaure pas les fronts perdus dans un filtre analogique. L'étalonnage CW de la voie lente ne garantit pas sa mesure sous bursts : vérifier les formes de tir, le rapport cyclique, la réponse non linéaire du détecteur et la conversion en puissance avant de l'utiliser pour l'énergie ou les moyennes.

**Révision après précision sur les tirs : ni 100 nF ni 22 nF ne sont validés pour des tirs de quelques microsecondes.** Réduire C22/C23 ne suffit pas : le calcul RMS, le rejet de la porteuse à 200 kHz, les autres filtres, le filtrage ADC et la durée finie du signal imposent un compromis. Ne pas annoncer une puissance instantanée exacte ni un délai de sécurité avec ces valeurs.

Commencer les essais avec une sinusoïde continue ou des tirs longs et **100 nF**. Si la mesure doit suivre des tirs courts, essayer **22 nF** : coupure théorique 18,07 kHz et constante RC 8,81 microsecondes, au prix d'une ondulation plus élevée. Ce sont deux configurations alternatives, pas deux condensateurs à monter en parallèle.

Pour un modèle RC linéaire isolé, le temps 10–90 % serait 2,20 fois la constante RC : environ 88 microsecondes à 100 nF et 19 microsecondes à 22 nF. Le détecteur RMS réel est non linéaire ; ces chiffres ne sont pas des délais garantis et doivent être mesurés. Les filtres successifs et le traitement ADC/logiciel ajoutent leur propre réponse. Ne pas choisir 22 nF uniquement pour gagner du temps sans vérifier erreur et ondulation à 200 kHz.

Il faut aussi décider si la mesure recherchée est la puissance pendant le tir ou une moyenne sur le cycle émission/repos. La moyenne logicielle de la tension VRMS n'est pas automatiquement la puissance moyenne : calibrer tension vers puissance, puis intégrer la puissance selon le temps.

Pour continuer sans minimum défini, caractériser expérimentalement des tirs de 1, 5, 10, 50 et 100 microsecondes, lorsque le générateur et la fréquence permettent les formes voulues ; documenter le nombre de cycles et la phase. Séparer deux fonctions : mesure moyenne/énergie calibrée par la chaîne lente, et surveillance rapide de crête/durée via une voie dédiée, avec comparateur/latch matériel si la protection le requiert. La sortie VENV peut être étudiée, mais les temps nanosecondes publiés à haute fréquence ne constituent pas une performance acquise pour notre montage à 200 kHz et filtres modifiés. Une acquisition de forme d'onde ou une détection de crête dédiée peut être nécessaire ; aucun composant ni réseau rapide n'est encore dimensionné ici.

## Sorties vers le STM32 : base d'adaptation, pas changement de porteuse

- **R1, R2 : 10 kohms, 1 %**, résistances série après VRMS.
- **R8, R9 : 20 kohms, 1 %**, résistances de sortie vers GND.
- **C3, C4 : 1 nF**, aux noeuds Analog1_ADC/Analog2_ADC vers GND.

Ce pont réduit la tension par environ 2/3. En incluant les 100 ohms internes du détecteur, le rapport calculé vaut 0,66445 et la coupure du filtre de sortie environ 23,7 kHz. Une sortie de 3,8 V devient environ 2,53 V. Ce choix réserve une marge nominale par rapport à l'ADC 3,3 V ; il ne protège pas contre tous les défauts ou les alimentations séquencées. Si VRMS ne dépasse qu'un petit niveau après atténuation, ce pont pourra réduire inutilement la résolution : ajuster après définition du niveau prélevé.

La source vue par l'ADC est d'environ 6,7 kohms. Prévoir un temps d'acquisition ADC suffisant, à calculer avec la fiche STM32 ; ajouter un buffer si la cadence/erreur visée le nécessite. Une protection d'entrée et le comportement quand une seule carte est alimentée restent à dimensionner. J10/J11 sont situés avant le pont : mesurer avec une entrée oscilloscope haute impédance, pas une terminaison 50 ohms.

## Valeurs de base des autres passifs visibles

Ces valeurs ne dépendent pas de la porteuse 200 kHz–2 MHz. Elles complètent les champs encore vides pour préparer le prototype :

- **R3, R4, R5 : 10 kohms**, résistances de rappel des signaux logiques ; fonctionnement du latch au démarrage encore à vérifier.
- **C1 : 10 microfarads**, réservoir 12 V ; si polarisé, positif sur +12 V.
- **C2 : 100 nF**, découplage 12 V.
- **C5, C12 : 330 nF**, entrées des régulateurs.
- **C6, C13 : 100 nF**, sorties des régulateurs.
- **C7, C10, C14, C16 : 10 microfarads**, réserves locales, positif vers leur rail si polarisées.
- **C8, C11, C15, C17 : 100 nF**, découplages locaux.
- **C9 : 10 nF**, broche CONT du 555 vers GND ; ce n'est pas un condensateur de temporisation de la porteuse.
- **C28, C29 : 100 nF**, découplages locaux VPOS des détecteurs.
- **C30, C31 : 1 microfarad**, réserve locale supplémentaire VPOS, en complément des 100 nF. Ce choix de prototype remplace les 100 pF du schéma RF d'origine ; si un découplage très haute fréquence est nécessaire après mesure, ajouter une empreinte séparée pour 100 pF sans supprimer les 100 nF.

Placer les 100 nF près des broches d'alimentation, avec retour GND court. Les capacités plus grandes ne corrigent pas une mauvaise implantation. Le rail 5 V doit rester dans la plage de fonctionnement des ADL5511 et alimenter la Nucleo sans surchauffer U7 ; bilan de courant et thermique à faire avant fabrication.

## Connexions et composants à corriger ou préciser

1. **U8/U9 EP, broche 17 du symbole LCSC : GND.** Supprimer les marques de non-connexion visibles. COMM, broche 5, doit aussi aller au plan GND.
2. **ENBL, broche 4 : +5 V**, pour détecteurs toujours actifs. Ne pas la piloter directement par une sortie 3,3 V sans adaptation. Le fabricant impose une contrainte sur la montée d'alimentation lorsque ENBL est attachée à VPOS ; vérifier une montée inférieure à 20 ms ou prévoir une commande d'activation retardée adaptée.
3. **FLT1 vers GND ; FLT2/FLT3/FLT4 vers +5 V** : ne pas uniformiser tous les retours de condensateurs sur GND.
4. Garder les broches NC des ADL5511 non connectées ; VENV/EREF peuvent rester inutilisées pour ce montage VRMS.
5. **D1/D2, U4/U5 : références encore manquantes.** Les relais statiques transportent TXgate/Status, pas la RF 200 kHz–2 MHz. Choisir leurs modèles selon courant, tension, polarité, état de repos et délai exigés. Dimensionner la résistance de chaque entrée LED selon leur fiche ; aucun courant d'entrée ne doit être présumé limité par le symbole générique. Les diodes dessinées ne remplacent pas cette résistance. Sans références, on ne peut pas donner une valeur de résistance ni une diode définitives.
6. **U6 est un latch, pas un timer de porteuse** dans ce schéma. Remplacer des capacités ne crée pas une surveillance autonome de durée de tir. Le watchdog U2 surveille les impulsions WD du logiciel, pas directement la durée RF. Temporisation anti-CW à concevoir séparément si requise.

## Niveau RF, calibration et critères avant de figer

### Précision apportée par l'utilisateur : Pulsar -40 dB, 1–100 W

Le [Pulsar C40-112-481/5N](https://www.pulsarmicrowave.com/product/directional_coupler/C40-112-481-5N) correspond aux caractéristiques citées : double coupleur, 0,1–500 MHz, couplage 40 +/- 1 dB, directivité minimale 20 dB, puissance maximale 200 W **pour un ROS de charge inférieur à 1,20:1**. La page affiche une disponibilité ; prix de 433 USD fourni par l'utilisateur, non confirmé par la page fabricant. Il s'agit d'un candidat pour le prototype SAR ; cette note ne remplace pas les décisions d'architecture SAFETY2 antérieures.

Calcul avec une sortie chargée nominalement en 50 ohms, pendant le tir :

- 1 W sur la ligne -> -10 dBm, 0,1 mW, 70,7 mV RMS au prélèvement.
- 10 W -> 0 dBm, 1 mW, 223,6 mV RMS.
- 100 W -> +10 dBm, 10 mW, 707,1 mV RMS.

Avec seulement la tolérance de couplage +/- 1 dB, le point 100 W peut atteindre environ +11 dBm, soit 0,794 V RMS équivalent 50 ohms. Les défauts, crêtes, tolérances de mesure et la charge réelle s'ajoutent : ce calcul ne les borne pas.

Pour cette plage nominale, aucun atténuateur supplémentaire n'est nécessaire a priori pour les essais ADL5511 ; conserver les capacités et ponts proposés, puis vérifier la linéarité basse fréquence et la marge au niveau le plus élevé. La précision annoncée aux fréquences élevées du détecteur ne peut pas être supposée à 200 kHz.

Raccordement fonctionnel : amplificateur -> trajet principal du coupleur -> charge/transducteur ; sortie de prélèvement direct -> J1 ; prélèvement inverse -> J2, selon le repérage fabricant. Prévoir les câbles/adaptateurs nécessaires des connecteurs N du modèle vers les SMA de la carte. La mesure de puissance réfléchie peut être bien inférieure à 1 W : son plancher dépend de l'isolation directionnelle et du détecteur. Avec une directivité de seulement 20 dB, la fuite directe devient un facteur important quand on cherche des rapports réfléchis de l'ordre de 1 % ; il ne faut pas présenter cette sensibilité comme garantie.

La spécification 200 W sous charge presque adaptée ne garantit pas la survie sous réflexion totale. Faire confirmer la tenue du modèle à charge ouverte/court-circuitée et puissance inverse avant de le retenir dans le montage de puissance.

Ne pas appliquer la puissance du Tomco directement à J1/J2. Pour des essais initiaux, viser des signaux prélevés modestes, par exemple -20 à +10 dBm pendant la portion active du tir ; cette plage est une cible de banc proposée et doit être vérifiée à nos fréquences. La limite absolue RFIN de la fiche n'est pas une plage normale de fonctionnement.

Le niveau maximal prélevé détermine l'atténuation à ajouter. Si le prélèvement a une atténuation totale A en dB : Pentrée,dBm = Pligne,dBm - A. Exemple de calcul, pas valeur retenue : 120 W donnent 50,79 dBm ; pour obtenir au plus +10 dBm, il faudrait au moins 40,79 dB d'atténuation totale, avant marge et tolérances. La directivité et la réflexion sont des caractéristiques du prélèvement V/I ou du coupleur amont, pas des ADL5511.

Tester chaque voie à 200 kHz, 500 kHz, 1 MHz et 2 MHz, à plusieurs amplitudes connues. Mesurer adaptation d'entrée, réponse VRMS stabilisée, offset, ondulation, écrêtage et réponse aux tirs les plus courts. Étalonner chaque voie et chaque fréquence utile. Tester la chaîne de prélèvement amont sur la même bande. La relation puissance de ligne/VRMS doit inclure le gain ou couplage du prélèvement, l'atténuation, le pont ADC et la calibration du détecteur.

Les points encore nécessaires pour figer : durée minimale des tirs, PRF/rapport cyclique, borne des niveaux prélevés en défaut et en crête, précision visée et délai de réaction admissible. Le niveau nominal est maintenant estimé pour le coupleur -40 dB. Cette carte de mesure lissée ne démontre pas l'objectif de coupure matérielle sub-microseconde du brief.

## Sources

- [ADL5511, fiche Analog Devices Rev. E](https://www.analog.com/media/en/technical-documentation/data-sheets/ADL5511.pdf) : broches page 8, équations de filtrage pages 17–20, calibration page 22, circuit d'évaluation pages 24–25. Les capacités proposées ont été calculées avec ces équations ; elles ne sont pas un montage 200 kHz qualifié par le fabricant.
- [UA78M, fiche Texas Instruments](https://www.ti.com/lit/ds/symlink/ua78m.pdf) : capacités d'entrée/sortie et caractéristiques électriques.
- [L78M, fiche STMicroelectronics](https://www.st.com/resource/en/datasheet/l78m.pdf) : régulateur 5 V et application.
- [NE555, fiche Texas Instruments](https://www.ti.com/lit/ds/symlink/ne555.pdf) : logique du latch et broche CONT.
- [STM32F401RE, fiche STMicroelectronics](https://www.st.com/resource/en/datasheet/stm32f401re.pdf) : entrée ADC et contraintes d'acquisition.
- Brief utilisateur conservé dans `docs/brief_initial_original.txt` ; capture actuelle du schéma reçue le 14 octobre 2026.
