# Filtres ADL5511 pour tFUS — dimensionnement du 20 octobre 2026

**Revue actualisée du 26 octobre :** voir [la revue des schémas seuls](revue_schemas_20261026.md). Les pôles nominaux ci-dessous sont conservés ; une analyse de charge de l'échantillonneur MCP3208 complète désormais le calcul RC. Le PCB expérimental est exclu.

**Audit du 22 octobre 2026 :** voir [l'audit complet et le domaine de qualification
proposé](audit_filtres_tfus_2026-10-22.md). Il couvre les 77 condensateurs du
schéma actif, précise les limites de l'acquisition et corrige le calcul des
seuils DAC chargés par les filtres de relecture. Les anciennes demandes ne sont
pas des exigences actuelles ; 100 µs reste une cible à qualifier, pas une
performance démontrée. Les valeurs ci-dessous sont conservées.

Les valeurs ci-dessous sont appliquées aux deux voies de `mesures_rms.kicad_sch`
et aux seules voies RMS CH0/CH1 de `monitoring_adc.kicad_sch`.
Il s'agit d'un dimensionnement nominal pour caractérisation, pas d'une précision
de mesure démontrée ni d'une carte qualifiée pour utilisation humaine.

## Périmètre retenu

- Porteuse électrique : 200 kHz à 2 MHz ; le domaine typique humain documenté
  par ITRUSST est plutôt 200–800 kHz. La borne 2 MHz vient du projet.
- Impulsion minimale de référence pour ce dimensionnement : 100 µs. Ce n'est
  ni une limite universelle tFUS ni une limite actuellement imposée par firmware.
- Cas bibliographiques représentatifs : 100, 200, 320–360, 500 µs, puis 20 ms.
- Espacements/duty cycles variables ; acquisition continue pendant les temps OFF
  et toute la décroissance du détecteur, pas une lecture unique par tir.
- Aucun changement de détecteur, de résistances de terminaison, d'empreinte ou
  de la voie de protection rapide sur J1. Aucun firmware de mesure d'énergie
  ou de fenêtres 10/60 s n'est implémenté par ce changement.

Références :

- [ITRUSST, consensus de reporting, 2024](https://pmc.ncbi.nlm.nih.gov/articles/PMC12436198/).
- [ITRUSST, consensus biophysique](https://pmc.ncbi.nlm.nih.gov/articles/PMC12632700/),
  description des porteuses et durées courantes, distincte des exigences du projet.
- [Fomenko et al., eLife 2020](https://elifesciences.org/articles/54497) :
  500 kHz, notamment 1 kHz et 10/30/50 % soit 100/300/500 µs par calcul.
- [Legon et al., Scientific Reports 2020](https://www.nature.com/articles/s41598-020-62265-8) :
  500 kHz, 360 µs, PRF 1 kHz, trains 500 ms.
- [Yu et al., Nature Communications 2021, rat](https://www.nature.com/articles/s41467-021-22743-7) :
  500 kHz, 200 µs, PRF 30–4500 Hz.

## Valeurs retenues et calculs nominaux

Les équations sont celles de la [fiche ADL5511 Rev. E, pages 17–20](https://www.analog.com/media/en/technical-documentation/data-sheets/ADL5511.pdf).
Pour chaque pôle RC : tau = R × Ctotal et fc = 1/(2π × tau).
Les résistances internes ne sont pas des résistances externes à ajouter.

- **C18/C20 : 100 nF conservés.** Couplage AC vers RFIN. Réactance 7,96 Ω
  à 200 kHz, 0,796 Ω à 2 MHz. La coupure dépend des impédances source/entrée ;
  ne pas utiliser simplement R6 × C18 pour la calculer. R6/R7 restent à 75 Ω.
- **C19/C21 : 1 nF conservés, FLT1 vers GND.** Avec 10 kΩ internes et 5 pF
  internes : tau = 10,05 µs, fc = 15,84 kHz. Filtre de référence, pas un
  passe-bas externe placé en série avec le signal RFIN.
- **C26/C25 : 4,7 nF au lieu de 22 nF, FLT2 vers +5 V.** Avec 400 Ω et
  0,4 pF internes : tau = 1,88016 µs, fc = 84,65 kHz.
- **C24/C27 : 8,2 nF au lieu de 33 nF, FLT3 vers +5 V.** Avec 250 Ω et
  0,8 pF internes : tau = 2,0502 µs, fc = 77,63 kHz.
  Ces deux pôles sont proches ; ils retirent la porteuse de la voie enveloppe
  avec moins d'étalement que les anciens pôles proches de 18–19 kHz.
  Leur modèle passif atténue 400 kHz, double de la porteuse minimale, d'environ
  28 dB. Ce nombre n'est ni l'ondulation finale VRMS ni une erreur d'énergie.
  VENV reste inutilisée ; ne pas présenter ce réglage comme une validation
  d'une nouvelle voie de protection rapide.
- **C22/C23 : 22 nF au lieu de 100 nF, FLT4 vers +5 V.** Avec 400 Ω et
  20 pF internes : tau = 8,808 µs, fc = 18,07 kHz. Compromis nominal entre
  rejet de porteuse à 200 kHz et suivi des impulsions >=100 µs. Une impulsion
  de 100 µs dure 11,35 constantes de ce pôle. Cela ne prouve pas le temps
  d'établissement exact de VRMS ni son erreur d'énergie : le calcul est non linéaire.
- **C3/C4 : 100 pF au lieu de 1 nF.** R1/R2 = 10 kΩ et R8/R9 = 20 kΩ
  conservés. Avec 100 Ω de sortie internes, Rth ≈ 6,711 kΩ : tau ≈ 0,671 µs,
  fc ≈ 237,2 kHz. Rapport du pont avec ces 100 Ω ≈ 0,66445, à étalonner.
  L'objectif est de limiter le lissage de tension après extraction RMS, avant
  élévation au carré numérique ; ce pôle ne constitue pas seul un filtre
  anti-repliement suffisant pour une acquisition de sécurité.
- **C66/C67 : 1 nF au lieu de 100 nF.** R40/R41 = 1 kΩ conservés : tau = 1 µs,
  fc = 159,15 kHz. Suppression du pôle de 100 µs sur les seules voies RMS du
  MCP3208. Les filtres C68..C73 des seuils/alimentations restent à 100 nF.
  Le MCP3208 multiplexé et le logger lent ne deviennent pas pour autant une
  acquisition continue des impulsions ; le chemin ADC interne STM32 est distinct.

Spécifier C3/C4 et C66/C67 en C0G, 5 %, 50 V. Pour les six condensateurs
de 4,7/8,2/22 nF, conserver le boîtier 0603 avec X7R 5 %, 50 V et vérifier
la capacité effective sous polarisation à partir de la référence réellement achetée.
Ne pas imposer 22 nF C0G dans un petit boîtier au détriment du budget.
Les tolérances des résistances internes ADL5511 ne sont pas bornées ici : les
fréquences ci-dessus ne sont donc pas des limites garanties au pire cas.

## Traitement nécessaire après ce dimensionnement

La moyenne de puissance doit porter sur une grandeur proportionnelle au carré
de l'amplitude, et non sur la moyenne des tensions VRMS ensuite élevée au carré.
Corriger gain/offset et convertir vers puissance, puis intégrer dans le temps.
Ne pas interpréter le plateau/maximum d'une impulsion transitoire comme son
énergie, et ne pas supprimer les échantillons après sa fin.

Une cible d'acquisition à étudier reste 200 kéch/s par voie RMS dans le STM32,
timer + DMA, avec conversion de séquences de deux canaux sans trous. Cette
cadence n'est ni programmée ni validée ici. L'impédance source d'environ 6,7 kΩ,
le temps d'échantillonnage ADC, la capacité parasite, les résidus de porteuse et
leur repliement doivent entrer dans le budget d'erreur. Un zéro ADC ou une sortie
lissée ne prouve jamais l'absence de RF ; conserver la surveillance matérielle.

Les fenêtres 10/60 s sont un calcul ultérieur à partir des énergies, pas des
constantes RC de 10/60 s. Leur choix doit correspondre aux simulations et à la
limite physique recherchée, avec une surveillance de durée d'émission séparée.

## Vérification et limites

Sauvegarde complète des sources avant intervention :
`tmp/before_tfus_filters_20261020/`.

Le contrôle KiCad a révélé des branches de contre-réaction de U29A..D aboutissant
sur des fils non scindés sans jonction. Les broches négatives 2/6/9/13 étaient
exportées non connectées. Les quatre jonctions ont été rétablies ; cela remet
les buffers en suiveurs sans ajouter de composant.

`tools/check_tfus_filters.py` vérifie les dix valeurs, les empreintes inchangées,
les connexions conservées hors ajout explicite des quatre contre-réactions,
et reproduit les calculs nominaux depuis les deux netlists exportées.
`tools/verify_hardware_control.py` vérifie les affectations et scénarios de la
protection numérique ; ce n'est pas une simulation analogique.

ERC avant : 14 signalements. ERC après : 2 erreurs préexistantes d'étiquettes
non raccordées sur la page racine, sans nouvelle exclusion. Aucun PCB ni firmware
n'est modifié. Les sorties analogiques, la réponse des amplificateurs, le rejet
de porteuse, le comportement impulsionnel et la précision électrique restent
à qualifier. Les données constructeur ne fournissent pas à elles seules une
garantie chiffrée d'erreur pour des impulsions de 100 µs à 200 kHz.
