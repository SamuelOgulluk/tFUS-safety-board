# Audit des filtres tFUS et limites de fonctionnement

Date : 22 octobre 2026. Source : export neuf du projet actif
`board_safety/board_safety.kicad_sch`, enregistré dans
`tmp/audit_filters_current.xml`. Les anciennes demandes ne sont pas considérées
comme des exigences actuelles. Aucun composant, PCB ou firmware n'a été modifié
par cet audit.

## Conclusion

Les valeurs actives constituent une base cohérente de caractérisation pour une
porteuse de 200 kHz à 2 MHz et des impulsions d'au moins 100 µs. **Il n'est pas
possible de déclarer tous les filtres correctement dimensionnés pour une mesure
de sécurité garantie.** Le rejet de repliement, la précision en énergie des
impulsions, l'acquisition continue et la latence complète ne sont pas démontrés.
Le logger existant est une télémétrie lente. Les moyennes thermiques et le contrôle
automatique de durée ne sont pas fournis par les RC.

On peut conserver les valeurs pour les essais décrits ci-dessous. Les réduire
encore pour rendre la voie « plus rapide » ne résoudrait pas ces limites.

## 1. Domaine explicitement retenu pour la première qualification

Ce domaine est une **cible d'ingénierie proposée et documentée**, pas une plage
déjà qualifiée ni une autorisation d'exposition. Il n'est pas actuellement imposé
par un firmware opérationnel. Le mot « tFUS » ne suffit pas à définir un signal.

- **Porteuse électrique : 200 kHz à 2 MHz.** Tester au minimum 200, 500, 800 kHz,
  1 et 2 MHz. La borne 2 MHz est une exigence de bande du projet ; les exemples
  humains cités ci-dessous utilisent 500 kHz.
- **Durée active PD : au moins 100 µs.** À 200 kHz cela représente 20 cycles ;
  à 2 MHz, 200 cycles. En dessous : hors du domaine de mesure RMS retenu.
  Ce choix est un minimum de conception, pas un minimum universel de la littérature.
- **Première plage de PRF à qualifier : 1 à 1000 Hz, avec temps OFF ≥ 100 µs**,
  donc `PD ≤ 1/PRF − 100 µs`. À 1 kHz : PD entre 100 et 900 µs ; à 50 Hz :
  PD au plus 19,9 ms. Les impulsions isolées restent un cas d'essai distinct.
  Ce temps OFF est une marge de départ pour caractérisation ; il ne garantit pas
  à lui seul un retour à zéro du détecteur réel.
- **Premiers trains à qualifier : jusqu'à 500 ms.** Cette borne limite la
  campagne initiale, elle ne provient pas d'une coupure RC. Les trains plus longs,
  le CW et les PRF > 1 kHz restent des essais supplémentaires sur charge fictive.
  Le circuit analogique n'impose pas de durée maximale autonome de train.
- **Forme : sinusoïde à amplitude fixe, impulsions rectangulaires ou rampes
  explicitement définies.** Pas de garantie de restitution des rampes courtes,
  des modulations arbitraires, chirps ou signaux de quelques cycles.
- **Entrées J1/J2 : uniquement prélèvements atténués du coupleur.** Pour une ligne
  nominalement adaptée de 1 à 100 W et un couplage idéal de −40 dB, les niveaux
  disponibles seraient −10 à +10 dBm, soit environ 0,1 à 1 V crête sous 50 Ω.
  Cette conversion ne garantit ni l'impédance réelle du montage ni la précision
  du coupleur. Le prélèvement −50 dB du Tomco exige un autre étalonnage.
- **Énergie/puissance : aucune précision chiffrée revendiquée actuellement.**
  Critère de réception proposé : erreur d'énergie électrique par train ≤ 5 %
  par rapport à une acquisition RF étalonnée, sur toute la plage finalement
  acceptée. C'est un objectif de banc à vérifier, pas un résultat ni un seuil
  clinique. Prévoir une garde de sécurité distincte pour l'incertitude totale.
- **Détection rapide : événement électrique de dépassement sur J1.** Aucune
  garantie globale « RF coupée en moins de 1 µs » à partir du début du défaut.
  Mesurer séparément le délai après franchissement réel du seuil et le délai
  depuis l'apparition du défaut, avec phase RF et suramplitude variables.

Le rapport cyclique doit découler de PD et PRF, puis inclure les pauses entre
trains. Les limites d'exposition acoustique, de température et de durée de session
restent propres au transducteur, à l'étalonnage et au protocole. Les valeurs du
brief initial ne doivent pas être traitées comme une validation réglementaire.

## 2. Cahier des charges éclairé par la littérature

[ITRUSST, reporting, 2024](https://arxiv.org/html/2402.10027v1) demande de décrire
porteuse, impulsion, rampes, répétition, trains et répétition des trains. Il faut
donc qualifier plusieurs échelles temporelles ; une coupure RC unique ne définit
pas la compatibilité tFUS. Ce consensus de reporting ne fixe pas un domaine
électronique universel ni des limites de sécurité.

[Fomenko et al., eLife 2020](https://elifesciences.org/articles/54497) utilisent
500 kHz, notamment 1 kHz et des rapports cycliques de 10, 30 et 50 % : les durées
correspondantes, calculées par PD = DC/PRF, sont 100, 300 et 500 µs. Les durées
de sonication explorées comprennent 0,1 à 0,5 s. Cela justifie d'inclure 100 µs
dans la qualification initiale, sans prouver la précision de notre détecteur.

[Legon et al., Scientific Reports 2020](https://www.nature.com/articles/s41598-020-62265-8)
décrivent 500 kHz, des impulsions de 360 µs, PRF 1 kHz et trains de 500 ms.

[Yu et al., Nature Communications 2021](https://www.nature.com/articles/s41467-021-22743-7)
emploient chez le rongeur 500 kHz, 200 µs et des PRF de 30 à 4500 Hz.
À 4500 Hz, OFF ≈ 22,2 µs : ce protocole est volontairement hors de notre première
plage de qualification. Un exemple animal n'est pas une exigence humaine.

[ITRUSST, consensus de sécurité, révision 2025](https://arxiv.org/abs/2311.05359)
traite la sécurité biophysique dans un cadre distinct du dimensionnement RC.
Une mesure électrique ne constitue pas une mesure directe de la pression
intracrânienne ni de l'échauffement du crâne.

## 3. Audit de chaque famille de filtres

Les calculs suivants sont nominaux. Les résistances internes des détecteurs,
la capacité sous polarisation, les tolérances, le câblage et les impédances réelles
ne sont pas intégralement bornés.

### Couplages RF

**C18/C20 = 100 nF ; R6/R7 = 75 Ω.** Réactance de 7,96 Ω à 200 kHz et 0,796 Ω
à 2 MHz. Valeurs plausibles pour le prototype ; conserver. R6/R7 sont des
terminaisons shunt en amont des condensateurs, pas les résistances d'un simple
RC série. La coupure et la perte d'insertion nécessitent l'impédance RFIN et celle
du coupleur. La connexion simultanée de la branche rapide charge aussi J1.
Ne pas revendiquer une adaptation 50 Ω ou une erreur de gain garantie à 200 kHz
sur le seul calcul de réactance.

**C40 = 100 nF ; R11/R12 = 2,2 kΩ.** Avec source idéale et VBIAS assimilée à une
masse AC : gain ≈ 1/2, constante du passe-haut 440 µs, coupure ≈ 362 Hz.
Compatible nominalement avec la bande RF ; conserver. Ce n'est pas un passe-bas
de l'enveloppe. Les débuts/fins de bursts, la phase et le déplacement de ligne
de base sont à mesurer. Une constante de 440 µs ne signifie pas que l'amplitude
d'une sinusoïde RF décroît avec cette constante pendant un long tir.

### Filtres internes des deux ADL5511

Équations issues de la [fiche ADL5511 Rev. E, sections Circuit Description et
Applications Information](https://www.analog.com/media/en/technical-documentation/data-sheets/ADL5511.pdf).

- **C19/C21 = 1 nF, FLT1 vers GND :** avec 10 kΩ et 5 pF internes,
  τ = 10,05 µs ; fc = 15,84 kHz. Rapport porteuse minimale/fc ≈ 12,6.
  Référence interne basse fréquence ; conserver pour essais. Ne pas le confondre
  avec un passe-bas externe supprimant la RF sur RFIN.
- **C26/C25 = 4,7 nF, FLT2 vers +5 V :** τ = 1,880 µs ; fc = 84,65 kHz.
- **C24/C27 = 8,2 nF, FLT3 vers +5 V :** τ = 2,050 µs ; fc = 77,63 kHz.
  Les deux derniers pôles concernent l'enveloppe VENV, non utilisée. Leur
  atténuation passive calculée à 400 kHz vaut environ 28,1 dB. Conserver ;
  ce chiffre ne prouve pas l'ondulation ou la précision de VRMS et ne valide
  aucune protection rapide sur VENV.
- **C22/C23 = 22 nF, FLT4 vers +5 V :** avec 400 Ω et 20 pF internes,
  τ = 8,808 µs ; fc = 18,07 kHz. À 100 µs, PD/τ ≈ 11,35 : candidat raisonnable
  pour les essais, sans garantie d'énergie. Le détecteur RMS est non linéaire ;
  son temps d'établissement ne se déduit pas d'un RC linéaire unique.

Réduire FLT4 améliore potentiellement le suivi mais dégrade le lissage. À la
porteuse minimale, seulement 20 cycles sont présents dans une impulsion de
100 µs. Tester ondulation et erreur d'énergie à cette extrémité avant de changer
à nouveau C22/C23. Les condensateurs reliés à +5 V demandent une alimentation
localement propre : le rejet du bruit d'alimentation n'est pas validé ici.

### Sorties RMS et acquisition

**R1/R2 = 10 kΩ, R8/R9 = 20 kΩ, C3/C4 = 100 pF.** En incluant environ 100 Ω
de sortie : Rth ≈ 6,71 kΩ, τ ≈ 0,671 µs, fc ≈ 237 kHz. Gain du pont ≈ 0,6645
dans ce modèle. Conserver pour les essais d'impulsions ≥ 100 µs, avec étalonnage.
Les capacités d'entrée ADC, le câblage et la dynamique du détecteur sont à ajouter.

La voie STM32 prend ces signaux directement : elle ne bénéficie pas du buffer
U29 du MCP3208. Son temps d'échantillonnage doit être choisi pour cette impédance.
Une cible de 200 kéch/s/voie donne 20 échantillons par impulsion de 100 µs,
mais n'est pas actuellement une acquisition implémentée.

**R40/R41 = 1 kΩ, C66/C67 = 1 nF, après U29 MCP6004.** τ idéal = 1 µs ;
fc ≈ 159 kHz. Le [MCP6004](https://www.microchip.com/en-us/product/MCP6004)
a une bande typique de 1 MHz et un slew rate typique d'environ 0,6 V/µs :
le buffer ne peut pas être considéré comme instantané pour tous les échelons.
Le filtre est raisonnable pour une entrée ADC de télémétrie, à caractériser.
Il ne transforme pas le MCP3208 en enregistreur continu de chaque impulsion.

**Repliement non maîtrisé :** à 200 kéch/s/voie, Nyquist = 100 kHz ; les pôles
externes 237 et 159 kHz sont au-dessus. Le résidu de redressement à deux fois la
porteuse commence à 400 kHz et peut se replier jusque vers le continu. Son niveau
doit être mesuré sur VRMS. Le filtrage interne FLT4 peut aider, sans constituer
ici une spécification garantie de rejet. Choisir ensuite cadence plus élevée,
filtrage adapté ou les deux à partir d'un budget d'erreur mesuré.

**Logger fourni :** 16 transactions de 24 bits par scan de huit voies, à environ
656,25 kHz, consomment déjà 585 µs de transfert SPI, hors délais et logiciel.
Les canaux sont successifs ; la recommandation actuelle de journalisation est
10 scans/s. Des impulsions de 100 µs peuvent être totalement manquées.
L'absence de point ADC élevé ne prouve donc jamais l'absence de RF.

Pour la puissance moyenne, corriger gain/offset et obtenir une grandeur
proportionnelle à la puissance avant l'intégration ; ne pas élever au carré
une tension moyennée arbitrairement. Inclure OFF et décroissance du détecteur.
Lisser la tension avant de la mettre au carré peut déjà biaiser l'énergie :
inclure la traîne est nécessaire mais ne constitue pas une correction universelle.

### Seuils du DAC et relecture : calcul couplé requis

**R15..R18 = 100 Ω ; C47..C50 = 1 nF**, puis **R42..R45 = 1 kΩ ;
C68..C71 = 100 nF** pour la relecture des quatre seuils.

Chaque sortie est un réseau en échelle non bufferisé : DAC → 100 Ω → seuil
(1 nF vers GND) → 1 kΩ → ADC (100 nF vers GND). Il est incorrect d'utiliser
uniquement 100 Ω × 1 nF pour annoncer le temps d'établissement du seuil.

Avec une sortie DAC idéale, le dénominateur de transfert vers la relecture est :

`1 + s × [R1 C1 + (R1+R2) C2] + s² × R1 R2 C1 C2`.

Les constantes des deux pôles sont **110,009 µs et 0,0909 µs** ; le pôle lent
est à **1,447 kHz**. Le nœud comparateur possède également une composante lente.
Pour un échelon pleine échelle et un critère d'établissement de la relecture à
une demi-LSB 12 bits, compter environ **0,99 ms dans ce modèle idéal**.

**Décision : conserver les composants et l'attente de 2 ms avant relecture/armement**
déjà prescrite, en attendant sa vérification au banc avec les tolérances et le
[DAC réel](https://www.ti.com/lit/gpn/dac80504). Ne pas mettre à jour ces seuils
pendant l'émission ; la logique désarme d'ailleurs pendant les transactions DAC.
Ces condensateurs filtrent des consignes continues ; ils ne doivent pas suivre
la porteuse ou chaque impulsion.

### Polarisation et supervision

**R13/R14 = 10 kΩ ; C41 = 100 nF et C42 = 1 µF en parallèle.** VBIAS nominale
1,25 V depuis la référence DAC 2,5 V ; τ à vide ≈ 5,5 ms, fc ≈ 28,9 Hz.
Un établissement de premier ordre à 0,1 % demanderait environ 38 ms.
Conserver ; à l'initialisation attendre au moins 40 ms à titre nominal, puis
vérifier VBIAS et les états de santé. L'armement dépend aussi des délais de
supervision plus longs. L'impédance de R12/branche RF peut modifier le transitoire.

**C51/C54 = 1 nF** sur SENSE U18/U19 : Rth des ponts ≈ 9,16 et 8,33 kΩ,
τ ≈ 9,16 et 8,33 µs, fc ≈ 17,4 et 19,1 kHz. Conserver pour limiter les parasites.
Ils retardent la détection de chute ; les superviseurs possèdent aussi leur
propre comportement dépendant du dépassement. Une chute très brève peut être
ignorée. Ce ne sont pas des protections RF submicroseconde.

**C52 = 33 nF et C55 = 10 nF**, broches CT : temporisations de reprise,
pas filtres de mesure. Selon la [fiche TPS3808](https://www.ti.com/lit/ds/symlink/tps3808.pdf),
`tD(s) ≈ C(nF)/175 + 0,0005`, soit 189,1 et 57,6 ms nominaux. Conserver ;
ne pas utiliser ces valeurs typiques comme délais maximum garantis.

**R26 = 10 kΩ et C57 = 1 nF**, U20 : maintien retriggerable de présence RF.
Attention : la formule simple `t = KRC` de la [fiche 74LVC1G123](https://assets.nexperia.com/documents/data-sheet/74LVC1G123.pdf)
est explicitement donnée pour CEXT > 10 nF. Notre CEXT vaut 1 nF : « 10 µs »
reste un ordre de grandeur à caractériser avec les courbes constructeur puis
sur matériel. Le maintien doit couvrir les intervalles entre événements à
200 kHz sans fusionner les temps OFF admis. Critères de banc proposés : présence
continue pendant la RF détectable et retour bas avant 100 µs après son arrêt,
pour tous les seuils et amplitudes retenus. RF_PRESENT n'est pas un chronométrage
fidèle des débuts/fins ni une preuve d'inhibition de puissance.

**R46/R47 = 1 kΩ ; C72/C73 = 100 nF**, surveillance des rails via U29 :
τ nominal = 100 µs, fc = 1,592 kHz. Conserver pour la télémétrie des rails ;
ne pas utiliser ces lectures filtrées à la place des superviseurs matériels.

### Références et découplages : inventaire complet

**C46 = 1 µF**, référence interne DAC, et **C76 = 1 µF**, référence ADC,
sont des réservoirs de référence. Vérifier stabilité, bruit et charge selon
leurs fabricants ; pas de fréquence de coupure déductible d'une résistance
de charge arbitraire.

Les **43 condensateurs d'alimentation** restants sont : C1/C2, C5..C8,
C12..C17, C28..C39, C43..C45, C53/C56, C58..C65, C74/C75,
C77..C80. Ce sont des découplages, pas des filtres dimensionnés selon la PRF.
Les valeurs de 100 nF, 330 nF, 1 µF et 10 µF sont conservées comme base de
schéma. Leur validation nécessite les exigences des régulateurs, les courants
transitoires, l'ESR, la capacité effective, le placement et les retours de masse.
Un inventaire de schéma ne démontre pas leur efficacité sur PCB.

Les **77 condensateurs actifs** sont ainsi tous classés dans
`audit_filtres_tfus_2026-10-22.json`, avec valeurs et réseaux extraits du schéma.
Les seuls RC explicitement calculés ne couvrent pas les pôles parasites d'entrée
OPA810, les capacités de comparateurs, les câbles et les sorties logiques.
R10 = 47 Ω sert à isoler la charge capacitive du buffer rapide ; sa coupure
dépend de cette charge. Ne pas y ajouter un condensateur de lissage arbitraire.

## 4. Limites fonctionnelles fermes

1. **RMS ≠ protection rapide.** La voie rapide observe la RF avant le détecteur,
   via C40/U12/U13 ; les filtres RMS ne sont pas dans ce chemin.
2. **La coupure < 1 µs pour tout défaut n'est pas garantie.** À 200 kHz, une
   demi-période dure 2,5 µs. Avec une fenêtre symétrique et un dépassement à peine
   supérieur au seuil, la phase peut retarder la prochaine détection vers cette
   échelle de temps, avant même les délais électroniques et du Tomco. Une impulsion
   sur quelques cycles peut aussi ne pas présenter la crête attendue.
3. **J2 n'a pas la protection rapide ajoutée sur J1.** Les puissances incidente et
   réfléchie sont mesurées selon le raccordement du coupleur ; leur ratio n'est pas
   une protection matérielle rapide et autonome de désadaptation actuellement.
4. **Les RC ne bornent ni durée de tir, ni train, ni exposition totale.** Ces
   bornes doivent être imposées dans la commande et vérifiées. Le monostable de
   présence se réarme avec les événements ; il n'est pas un timeout de tir.
5. **Aucun maximum de puissance admissible pour un sujet n'est établi ici.**
   Les chiffres en watts décrivent le prélèvement nominal, pas une dose autorisée.
6. **Aucune plage métrologique n'est actuellement démontrée sur matériel.**
   Le domaine proposé organise la qualification ; il ne doit pas être présenté
   comme une performance acquise.

## 5. Réception au banc pour fermer les limites

Sur charge fictive avec acquisition de référence étalonnée :

- Vérifier la réponse RF, l'adaptation et le gain des deux voies aux cinq
  fréquences définies, sur la plage d'amplitude retenue, sans écrêtage.
- Tester PD = 100, 200, 360, 500 µs, 1 et 20 ms, en choisissant à chaque fois
  une PRF respectant OFF ≥ 100 µs et la limite initiale de 1 kHz. Tester aussi
  des impulsions isolées et les bornes de phase/rampes.
- Acquérir la RF de référence et VRMS jusqu'au retour à zéro, mesurer énergie,
  ondulation, offset, dérive, répétabilité et erreur sur les trains ≤ 500 ms.
  Accepter uniquement les configurations respectant l'objectif d'erreur retenu.
- Faire varier la phase relative ADC/porteuse et la cadence : rechercher un
  biais DC par repliement. Vérifier absence de pertes DMA et saturation ADC.
- Vérifier les quatre seuils après échelons DAC, avec 2 ms d'attente ; contrôler
  VBIAS, mises sous tension, baisses de rails et reprise sans réarmement spontané.
- Mesurer maintien RF_PRESENT et latence de coupure J1 → RF Tomco, séparément
  depuis franchissement de seuil et depuis début du défaut. Publier les maxima
  mesurés avec amplitude, seuil, phase, température et charge.

Si le rejet et le suivi ne satisfont pas ensemble les critères, redimensionner
l'acquisition et le filtrage avec ces mesures. Il n'existe pas de nouvelle valeur
de condensateur permettant à elle seule de certifier ces performances.

## 6. Vérifications réalisées le 22 octobre

- Nouvelle netlist KiCad : valeurs et connexions actives utilisées, pas une
  ancienne capture ou une sauvegarde historique.
- `check_tfus_filters.py --after tmp/audit_filters_current.xml` : réussi pour les
  dix valeurs de condensateurs révisées, les empreintes et la connectivité prévue.
- `audit_tfus_filters.py tmp/audit_filters_current.xml` : 77 condensateurs classés,
  quatre réseaux seuil/relecture vérifiés et pôles couplés recalculés.
- `verify_hardware_control.py tmp/audit_filters_current.xml` : 106 affectations
  et 519 scénarios logiques réussis. Cela ne vérifie pas les délais analogiques.
- ERC KiCad : deux erreurs d'étiquettes non raccordées préexistantes,
  `RF_FRONT` et `RF_BACK` sur la racine ; rapport `tmp/audit_filters_erc.json`.
  Aucun changement d'exclusions. Le résultat n'est donc pas « zéro erreur ».
- Pas de simulation du détecteur non linéaire, d'essai physique, de programmation
  de Nucleo ou de validation acoustique effectué par cet audit.
