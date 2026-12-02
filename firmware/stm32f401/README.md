> Révision matérielle actuelle (3 novembre) : la Nucleo est désormais montée sur J14/J15 ; J5 est un accès de service non monté. Les noms des signaux MCU restent identiques. Le pont RMS vaut 4,99 kΩ / 20 kΩ (gain 0,80032), et les calibrations doivent être établies pour cette révision. Voir [le guide actuel](../../output/guide_actuel/index.html) et [le brochage des supports](../../docs/support_nucleo_brochage.csv). Les comptes rendus et l’audit matériel strict du 30 octobre/2 novembre décrivent leur révision antérieure ; ils ne constituent pas une validation de ces modifications.

# Firmware de la carte de sécurité — STM32F401RE

Application C pour NUCLEO-F401RE, compilée en ARM Cortex-M4 avec FPU. Elle remplace le fragment historique de monitoring. Le 2 novembre 2026, seuls trois symboles +3,3 V ont été ajoutés à la feuille sécurité pour alimenter U63/U64/U65 ; les éléments existants et le PCB restent inchangés. Aucun microcontrôleur n’a été flashé et aucune émission RF n’a été commandée.

## Où commencer

Les images sont dans `build/production/circuit_safety.elf` et `.bin`. La version de banc est dans `build/bench/`. La variante `build/production_uart1/` utilise TX/RX de J5 au lieu du port virtuel ST-LINK. Le raccordement utilise J5 ; l’ancienne feuille support_nucleo n’est pas dans la hiérarchie active, et le CSV historique J14/J15 ne fait pas foi. Le brochage détaillé est dans `pinmap.csv` ; le bilan des vérifications est dans `build/verification.json`.

**La version de production refuse la configuration avec le profil d’exemple.** Les coefficients réels du coupleur, des détecteurs, du transducteur et des délais de coupure ne sont pas encore mesurés. Le profil fourni est explicitement synthétique ; il ne permet aucune conclusion médicale. La version de banc accepte ce profil uniquement pour caractériser le système sur une charge et des signaux de test.

## Fonctionnement

Au démarrage, Out et CONFIG_VALID restent bas. Les demandes de gamme restent à zéro. La carte échantillonne PA0 et PA1 en continu, avec ADC1 déclenché par TIM2 et transfert DMA. La cible est 200 000 paires par seconde, donc dix paires pendant une impulsion de 50 µs. Les deux conversions sont successives, pas simultanées.

La fenêtre courte est configurable de 1 à 1 000 ms ; la fenêtre longue couvre 10 000 ms. L’historique est conservé entre tirs, après STOP et après effacement d’un défaut. Au démarrage, l’exposition antérieure est inconnue : le calcul impose dix secondes de mesure sans activité avant d’autoriser une configuration. Une perte de données impose à nouveau cette période de reconstitution ; un arrêt normal n’impose pas dix secondes de pause, mais un établissement calme de 20 ms et le respect du budget restant.

La GUI transmet un profil identifié, la fréquence, les plafonds électriques et acoustiques et la durée de permission. Le firmware abaisse le plafond incident selon le minimum des limites demandées, MI et ISppa, en utilisant les coefficients conservateurs du profil. Il limite la moyenne longue selon la limite ISpta convertie. Il choisit séparément la gamme de J1 et celle de J2, programme le DAC et vérifie ses registres.

Le DAC utilise sa référence interne 2,5 V : la netlist montre que VREF_2V5 n’est relié qu’à U17, C46 et TP5. La référence U38/HW_REF2V5 est distincte. Le pilote conserve donc la référence interne active ; GAIN=0x010F règle la division de référence par 2 et le gain par 2 sur les quatre voies (pleine échelle = VREF = 2,5 V, comme les broches REFDIV et GAIN câblées à 3,3 V) : la fiche déconseille ÷1 avec ×1 (VREF/DIV doit rester sous VDD/2 quand VDD < 5 V, sinon alarme de référence et sorties à 0 V). SYNC=0xFF0F conserve les bits réservés de la fiche et permet le chargement des quatre sorties par LDAC. La lecture SPI ne suffit pas : les tensions des quatre seuils sont ensuite relues via le MCP3208.

Après au moins 30 ms et deux scans cohérents après établissement, CONFIG_VALID monte et mémorise les gammes dans U78. Les retours ACT sont contrôlés. L’opérateur doit alors armer physiquement avec SW2. START ne peut monter Out qu’après cet armement et avec le bon identifiant de configuration. Une nouvelle configuration retire toujours les permissions avant toute écriture.

La durée maximale autorisée par le protocole logiciel est de 30 minutes, avec un minimum de 50 µs ; ce sont des bornes techniques du compteur, pas des prescriptions d’exposition. TIM5 programme une échéance d’arrêt ; son interruption retire Out et CONFIG_VALID, même si la boucle principale est occupée. La latence réelle d’interruption et d’extinction doit être mesurée. Le firmware ne génère ni porteuse ni train d’impulsions : l’AWG existant conserve cette fonction, et la permission de la carte encadre le tir.

## Moyennes et marge de sécurité

La mesure RMS est convertie en borne supérieure de puissance à partir du gain, du zéro, de l’erreur et du plancher du profil. Le carré est calculé avant l’intégration. L’acquisition reste continue, y compris après la fin du GATE : la décroissance du détecteur n’est pas jetée.

Pour éviter qu’un détecteur lent ou une mesure restée basse ne masque l’énergie d’une impulsion courte, le calcul garde aussi une borne fondée sur le plafond instantané programmé et le temps GATE_OUT effectivement capturé par TIM4. Chaque intervalle de 1 ms retient la plus grande de la mesure intégrée et de cette estimation conservatrice. Cette dernière est majorée pour l’incertitude temporelle, sans dépasser une milliseconde complète au plafond instantané. Choisir le plafond instantané du tir selon sa puissance prévue et la marge validée, plutôt que laisser un plafond global élevé pour une émission très faible. Il s’agit d’un budget supérieur de sécurité ; il peut couper avant une moyenne issue de la seule mesure RMS.

Une réserve d’énergie couvre le temps nécessaire à la coupure si tout le logiciel cesse de progresser, jusqu’au watchdog externe et à l’extinction de l’amplificateur. Si la réserve dépasse à elle seule le budget d’une fenêtre, la configuration est refusée même pour un tir court : le délai de secours et le protocole réel devront être qualifiés ensemble. La valeur d’exemple de 20 ms n’est pas une mesure. Elle doit être remplacée et qualifiée sur le vrai système. L’exposition passée reste prise en compte même si l’on baisse le plafond du tir suivant.

Les coefficients acoustiques doivent être des bornes supérieures valides sur l’ensemble des conditions retenues. Le firmware ne mesure pas la pression acoustique, le champ spatial, la transmission crânienne, la température, ni la fréquence réelle de la porteuse. Le profil et l’AWG doivent correspondre au transducteur, à la fréquence et au régime qualifiés. Une moyenne électrique sur 10 s ne devient pas automatiquement une ISpta réglementaire ou une garantie thermique.

## Défauts et watchdogs

Un dépassement RMS ou de moyenne, une erreur de seuil/gamme, une acquisition périmée, une perte de liaison, un dépassement de capture, un arrêt matériel ou une incohérence de sortie retire Out et CONFIG_VALID. Un état FAULT ne se réarme pas tout seul. CLEAR ne vide pas l’historique ; reconfigurer puis réappuyer sur SW2 reste nécessaire.

Le watchdog externe reçoit des fronts descendants espacés de 4 ms, produits par la boucle principale après les contrôles. Aucun timer ou ISR ne le maintient en vie indépendamment de cette boucle. L’IWDG interne est activé ; un défaut traité correctement peut rester affiché en entretenant uniquement l’IWDG, tandis que le watchdog externe reste arrêté. Un blocage complet finit par réinitialiser le MCU, avec permissions basses et nouvelle attente de démarrage.

La GUI doit envoyer un heartbeat valide au moins toutes les 50 ms. La limite demandée doit rester entre 50 et 250 ms. Les trames portent une session, un numéro croissant et un CRC32. Une ancienne trame ne renouvelle pas le délai. Un STOP avec CRC valide est toujours accepté, même provenant d’une ancienne session. ESTOP (arrêt d’urgence) est accepté de la même façon mais verrouille le défaut STOP : la carte reste en FAULT jusqu’à un CLEAR. Le protocole n’est pas une authentification contre un hôte hostile.

## Horloge de la Nucleo

Le cœur fonctionne à 80 MHz à partir du MCO 8 MHz du ST-LINK en HSE bypass. Le firmware exige cette source : il ne remplace pas silencieusement l’horloge par le RC interne. Le contrôle CSS retire les permissions via NMI si la source disparaît. Sur MB1136 C-02 ou plus récente, cette configuration est normalement prévue ; sur une ancienne carte, vérifier les ponts selon UM1724, section 7.9.1 : SB55 ouvert, SB54 fermé, SB16/SB50 fermés, R35/R37 retirées. Ne modifier la carte qu’après vérification de sa révision. Garder le ST-LINK alimenté, y compris pour la variante USART1. Aucune liaison USB du MCU cible ni quartz externe supplémentaire n’est utilisé.

## Interface PC

Par défaut : USART2 sur PA2/PA3, 115 200 bauds, 8N1, via le port virtuel USB du ST-LINK de la Nucleo, avec ses ponts série par défaut. L’autre image utilise USART1 sur PA9/PA10 et J5/9–10. Ce sont des niveaux logiques 3,3 V ; un connecteur DB9 ne garantit pas une interface RS-232 compatible.

L’adaptateur Python est `tools/safety_client.py`. Son thread de réception ne produit aucun heartbeat. La vraie boucle de supervision de la GUI doit appeler `renew()` régulièrement ; un thread indépendant qui continuerait pendant un blocage de la GUI annulerait cette protection. L’adaptateur et le protocole sont fournis, mais les boutons de la GUI voisine n’ont pas été modifiés dans cette tâche.

Installer `tools/requirements.txt` avec le Python utilisé par la GUI. Pour consulter une carte, sans démarrer de tir :

```powershell
python firmware/stm32f401/tools/safety_client.py --port COM5
```

Le numéro de port est à remplacer. Le programme ne démarre un tir qu’avec une configuration, l’option explicite `--start` et un armement physique. Ne pas utiliser l’exemple synthétique sur un sujet. Le simulateur natif de protocole est un outil de test PC ; il ne simule pas les circuits analogiques ni le STM32.

## Compilation et tests

Depuis le dossier du projet, avec Python 3 :

```powershell
python tools/setup_firmware_toolchain.py
python firmware/stm32f401/build.py
python firmware/stm32f401/build.py --bench
python firmware/stm32f401/run_checks.py
```

Le compilateur portable Zig 0.14.1 est téléchargé depuis le site officiel et vérifié par SHA-256. Les en-têtes CMSIS et le démarrage ST sont figés par révision ; leurs licences et empreintes sont dans `vendor/`. L’application utilise les registres CMSIS, sans dépendance à un projet Cube généré ou à FreeRTOS. Aucun téléchargement n’est nécessaire après installation du compilateur et des sources.

Pour intégrer des mesures réelles, copier le JSON d’exemple et remplacer tous les coefficients. `--profile chemin.json` génère l’objet de calibration en lecture seule dans l’image. Un profil marqué qualifié exige tous les enregistrements de qualification ; ces déclarations ne remplacent pas les mesures et la revue. La fréquence du tir doit correspondre exactement au profil dans cette première version. Une table multifréquence pourra être ajoutée en logiciel, sans nouvelle broche.

Les tests du cœur C, des pilotes SPI et du protocole ont passé, dont 100 000 octets aléatoires dans le parseur. Après ajout d’un cas de régression supplémentaire, Windows a bloqué les nouveaux exécutables (erreur 4551). Le dernier cas et les sept scénarios Python ↔ serveur C restent donc non exécutés sur cette machine. Les onze tests Python indépendants passent, y compris l’ordre des huit voies de diagnostic. `build/verification.json` distingue ces résultats. Le contrôle d’application Windows n’a pas été désactivé ; lancer en administrateur n’est pas présenté comme une solution à ce blocage.

## Ce qui reste avant de fabriquer ou d’émettre

Le F401RE dispose des broches, ADC, timers, SPI, RAM et flash nécessaires aux fonctions développées. Le binaire utilise environ 22 ko de flash et 42 ko de RAM statique, avec 8 ko réservés pour la pile et environ 47 ko supplémentaires libres. Ce constat ne prouve pas les délais sur la carte.

Les trois anomalies d’alimentation U63/U64/U65 ont été corrigées : VDD et les découplages associés rejoignent le +3,3 V. L’ERC du 2 novembre ne rapporte aucune erreur ni avertissement. L’audit exporte désormais les schémas courants et vérifie leurs chemins ADC réels. Le choix du F401RE n’impose pas d’ajout de composant pour exécuter ce logiciel, mais les calibrations, la thermique des alimentations, les séquences d’alimentation, la directivité du coupleur, les voies de coupure et les pannes analogiques demandent des essais réels. Voir `ACCEPTATION_BANC.md` et le bilan de compatibilité dans `docs/firmware_compatibilite_hardware_20261102.md` à la racine du projet.

Le firmware n’atteste pas une tolérance à toutes les pannes uniques, une absence de bugs ou une conformité médicale. Il ne détecte pas à lui seul un commutateur analogique bloqué, un câble de prélèvement débranché, ni une calibration erronée mais déclarée valide. La protection rapide reste matérielle ; la présence d’un heartbeat correct ne prouve pas qu’un logiciel arbitrairement erroné calcule juste.

## Corrections du 2 novembre 2026

L’horodatage est relu après la récupération d’un bloc DMA : une interruption survenue après l’heure mémorisée en début de boucle ne peut plus provoquer une fausse alarme par soustraction non signée. La capture TIM4 ne lit que les CCR signalés, contrôle le dépassement après lecture et ne ré-efface plus CCxIF après les lectures CCR ; un front ultérieur reste donc en attente. Après dépassement, les permissions sont retirées, le niveau GATE est resynchronisé et l’historique est déclaré incertain. Le changement de mode SPI désactive explicitement SPI2 avant de modifier CPHA.

Les trois variantes ont été recompilées après ces corrections. Le cœur C n’a pas changé depuis ses derniers tests réussis ; les modifications des pilotes STM32 restent à exécuter et à mesurer sur cible. Les nouveaux tests C PC restent bloqués par Windows (4551). L’adaptateur PC fournit aussi les noms des huit codes ADC, sans modifier le format binaire du protocole. Les canaux exacts sont décrits dans [PROTOCOL.md](PROTOCOL.md#canaux-analogiques-effectivement-câblés).

## Entrée TR de l’IRM (PB6)

Le signal TR de l’IRM (TTL 0–5 V) arrive sur le BNC J24, traverse l’optocoupleur U102 (isolation galvanique) puis l’inverseur U103, et atteint PB6 (J15, broche 18) configurée en capture TIM4_CH1, front montant, filtre d’entrée de 3,2 µs. Chaque front accepté (intervalle ≥ 200 µs) est horodaté sur la même base de temps que GATE et envoyé au PC par un message 0x83 (voir PROTOCOL.md). Cette voie est purement informative : elle n’intervient jamais dans une décision de sécurité. L’optocoupleur ajoute au front un retard et une gigue de quelques microsecondes à quelques dizaines de microsecondes (non mesurés).

## Délai de stabilisation du contacteur de l'ampli (24 novembre 2026)

`START` (déblocage de la gate) est refusé tant que `PA_PWR_REQ` n'est pas actif depuis 2 s (`FW_PA_SETTLE_US`, dans `include/app.h`) : séquence conseillée par Tomco (secteur, puis alimentation interne, puis déblocage) et appel de courant à la mise sous tension (25 A à 115 V, 40 A à 230 V). Le refus est une réponse d'erreur, pas un défaut. Le bit 256 du statut (`I_PA_READY`, client Python : `pa_power_ready`) indique que le délai est écoulé. Sans sortie `PA_PWR_REQ` enregistrée, aucune attente. Vérifié : compilation des trois variantes, 12 tests Python. Le nouveau cas C du fichier `tests/test_firmware.c` compile mais n'a pas tourné (Windows bloque l'exécutable, erreur 4551, comme les cas précédents). Sauvegarde avant : `docs/archives/avant_delai_pa_20261124/`.

## Protections logicielles et correctifs de charge (24 novembre 2026)

Issus de la simulation du binaire (`simulation/README_simulation.md`). Le code ajouté est volontairement découpé en petites fonctions commentées.

**Charge et démarrage**
- Les flottants utilisent désormais l'unité matérielle (`-mcpu=cortex_m4+vfp4d16sp` dans `build.py`). Avant, le compilateur les émulait par logiciel et une boucle de traitement ADC prenait 2,75 ms pour 0,5 ms de budget.
- `fw_sample_block()` traite un bloc de 100 paires sans division par échantillon.
- L'ADC ne démarre qu'après `fw_init()` (`board_sampling_start()`) : plus de défaut au démarrage.
- Les rapports TR ne sont émis que s'il reste 256 octets dans le tampon d'émission (1 Ko) : une rafale de TR ne prive plus le statut de sa place.
- La programmation du DAC se fait par étapes (`dac80504_job_step()`, une étape de moins de 30 µs par tour de boucle) au lieu d'un bloc de 550 µs. `fw_configure()` rend la main aussitôt, `fw_dac_service()` termine la programmation ; un échec ou un dépassement de 20 ms lève `F_DAC`.

**Protections ajoutées (nouveaux bits de défaut dans `safety_core.h`)**

| Bit | Défaut | Détecte |
|---|---|---|
| 19 | `F_STACK` | débordement de pile (16 mots sentinelles au-dessus de `_ebss`) |
| 20 | `F_INTEGRITY` | invariant d'état violé (`fw_check_invariants`), limites ou seuils altérés depuis la configuration (CRC scellé), calibration altérée en flash |
| 21 | `F_FLOW` | une étape obligatoire de la boucle n'a pas été exécutée pendant une période de 4 ms du watchdog |
| 22 | `F_RESET` | démarrage après un reset du watchdog, logiciel ou basse consommation : la carte démarre en défaut, CLEAR obligatoire |
| 23 | `F_RF_STUCK` | RF_PRESENT sans gate (entrée ni sortie) pendant 2 ms : l'ampli ignore la gate ; le défaut ouvre le contacteur secteur (PA_PWR_REQ) |

- Les invariants (par exemple « Out actif implique état FIRING ») sont vérifiés à chaque tour dans `fw_poll()`. Les contrôles de CRC se font toutes les 10 ms et juste avant chaque tir (`fw_start`).
- Le watchdog externe n'est servi que si le déroulement est complet (module `flow_monitor`), en plus des conditions précédentes.
- Le CRC32 utilise une table de 16 entrées (`crc32.c`) : quatre fois plus rapide, résultat identique (`123456789` donne `0xCBF43926`).

**Vérifications** : 100 423 assertions natives (dont celles de `tests/test_monitors.c`), fuzz structuré de 20 millions de pas avec les invariants du produit contrôlés après chaque pas, et simulation du binaire (voir `simulation/`).

**Hors périmètre** : CRC de l'image flash complète (demande une étape de build qui l'écrit dans l'image), MPU, redondance des sorties.
