# Protocole série v1

Transport : 115 200 bauds, 8 bits, sans parité, un stop. Les entiers et floats du protocole sont little-endian. Les floats sont IEEE-754 binary32. Les transactions SPI ont leur propre format, distinct de ce protocole.

Une trame contient, dans l’ordre : synchronisation A5 5A ; version u8=1 ; type u8 ; longueur de charge u16 ; séquence u32 ; session u32 ; charge de 0 à 128 octets ; CRC32 u32. Le CRC couvre version, type, longueur, séquence, session et charge, sans la synchronisation. Algorithme CRC32 ISO-HDLC : polynôme réfléchi 0xEDB88320, initialisation et XOR final 0xFFFFFFFF. Le test « 123456789 » donne 0xCBF43926. Taille totale : charge + 18 octets.

Le parseur a une taille fixe. Une trame partielle expire au prochain octet si plus de 50 ms se sont écoulées. Les données ne produisent aucune commande avant validation du CRC. Une trame invalide pendant une configuration active provoque une inhibition. Les numéros de séquence doivent progresser, avec gestion du rebouclage u32 ; les rejeux ne rafraîchissent pas le heartbeat.

## Commandes

- 1 STATUS : charge vide, renvoie une télémétrie. Ne renouvelle pas le heartbeat.
- 2 SESSION : charge vide, session non nulle choisie par le PC. Acceptée seulement sans configuration active ni tir. Ne vide pas l’historique ni un défaut.
- 3 CONFIG : 48 octets décrits ci-dessous. Retire les permissions avant traitement, puis programme et contrôle la configuration. Renvoie un digest CRC32 de la charge à reprendre dans START.
- 4 START : digest u32 de la configuration. Exige état READY, armement physique et contrôles à jour. N’arme pas le matériel à distance.
- 5 STOP : charge ignorée ; toute trame avec CRC valide est honorée, même si session ou séquence sont anciennes. Retire les permissions sans vider l’historique.
- 6 HEARTBEAT : charge vide, session courante et séquence nouvelle. Seule cette commande renouvelle le délai PC.
- 7 CLEAR : charge vide. Demande l’effacement du défaut si les entrées et mesures le permettent. Ne réarme pas, ne vide pas le budget.
- 8 ESTOP : arrêt d’urgence. Mêmes règles d’acceptation que STOP (charge ignorée, toute trame avec CRC valide est honorée, même d’une ancienne session). Verrouille le défaut STOP (bit 17) : état FAULT, Out et CONFIG_VALID retirés, donc CONFIG_OK puis CLEAR_N tombent et effacent ARMED ; le watchdog externe n’est plus servi tant que le défaut dure. Toute configuration est refusée jusqu’à un CLEAR accepté. Ne vide pas l’historique.

- 9 PA_POWER : charge de 1 octet (0 ou 1). Commande la sortie PC10 `PA_PWR_REQ` (J14 pastille 2), qui ferme (1) ou ouvre (0) le contacteur secteur externe de l'amplificateur par la voie isolée de la carte (porte ET avec PWR5_OK et WD_OK, puis photoMOS J25). Session et séquence comme HEARTBEAT. L'ouverture est toujours acceptée. La fermeture est refusée en défaut, pendant un tir, ou si la sortie n'est pas enregistrée. ESTOP, et la perte du PC (défaut HOST_LOST) retirent la demande ; elle n'est pas rétablie seule après CLEAR. Au démarrage et à la réinitialisation la sortie est basse. Procédure Tomco : arrêt = RF coupé (STOP), puis déblocage/désactivation/shutdown, puis `PA_POWER 0`, puis secteur ; la mise en route est l'inverse.

Les états sont BOOT=0, SAFE=1, PREPARING=2, WAIT_ACK=3, READY=4, FIRING=5, FAULT=6.

## CONFIG, 48 octets

Quatre u32 : profile_id, frequency_hz, duration_us, short_window_ms.

Sept floats : forward_peak_w, reflected_peak_w, short_average_w, long_average_w, mi_max, isppa_max, ispta_max.

Un u32 : host_timeout_ms.

Toutes les puissances sont en watts électriques. ISppa et ISpta sont en W/cm². **La GUI existante utilise mW/cm² pour ISpta : 720 doit être converti en 0,72 avant l’envoi.** `config_from_gui()` effectue cette conversion et refuse les unités inconnues. La tension AWG `drive_v` n’est jamais assimilée automatiquement à la puissance RF ; les plafonds électriques nécessitent la calibration de l’amplificateur et du prélèvement.

La fréquence doit correspondre au profil embarqué. Les limites ne doivent pas dépasser les plafonds qualifiés du profil. Tous les champs flottants doivent être finis et strictement positifs. La durée doit être entre 50 µs et 30 minutes, la fenêtre courte entre 1 et 1 000 ms, le délai PC entre 50 et 250 ms. Ces bornes techniques ne définissent pas une exposition clinique autorisée.

## Réponses

Type 0x81 ACK ou 0x82 ERROR : cinq u32 — commande, résultat (0 succès / 1 refus), digest, état, défauts.

Type 0x80 STATUS : 96 octets, dans cet ordre :

- dix u32 : version de télémétrie=1, état, défauts, profile_id, flags du profil, profil utilisable, temps MCU en µs, entrées, gammes demandées, digest ;
- six floats : deux puissances RMS majorées, deux moyennes supérieures courte/longue, deux plafonds instantanés ;
- huit u16 : codes MCP3208 CH0 à CH7 ;
- quatre u32 : âge ADC interne en µs, âge du scan MCP3208, millisecondes d’historique constituées (maximum 10 000), configuration active.

Type 0x83 TR : 20 octets, envoyé spontanément (hors réponse à une commande) à chaque front montant du signal TR de l’IRM reçu sur le BNC J24 (carte : optocoupleur puis PB6 / TIM4_CH1, horodatage au µs sur la même base de temps que GATE). Cinq u32 : numéro du front depuis le démarrage (à partir de 1), horloge MCU en µs (même horloge que le temps MCU de STATUS), intervalle depuis le front précédent en µs (0 pour le premier), fronts rejetés cumulés (intervalle inférieur à 200 µs), fronts perdus cumulés (file pleine ou capture écrasée). Information de surveillance : le micrologiciel n’en déduit aucune autorisation ni aucun arrêt, et un message perdu (file UART pleine) n’est pas renvoyé. Le client Python les expose par `SafetyClient.tr_events()`.

Type 0x84 RAILS : 28 octets, envoyé spontanément environ une fois par seconde (après la première lecture, qui n'a lieu qu'hors tir). Sept u32 : masque des rails hors plage (bit0 12 V, bit1 6,5 V, bit2 5 V, bit3 3,3 V, bit4 alimentation de la Nucleo hors 3,0–3,6 V, bit5/bit6 écart entre la mesure MCU et les voies 5 V / 3,3 V du MCP3208, diagnostic seul), alimentation de la Nucleo en mV (déduite de VREFINT), tensions des rails 12 V, 6,5 V, 5 V, 3,3 V en mV, âge de la mesure en µs. Ces mesures viennent de quatre diviseurs sur la carte (R198–R205) lus par l'ADC du STM32 (PC5, PA6, PA7, PB1), indépendants des régulateurs de la carte. Fenêtres : 12 V 9,0–14,5 ; 6,5 V 6,0–7,0 ; 5 V 4,75–5,25 ; 3,3 V 3,1–3,5. Une fois la carte configurée, deux lectures consécutives hors fenêtre (bits 0 à 4) lèvent F_RAIL ; avant configuration, la mesure est seulement signalée. Aucune lecture pendant un tir (la dernière valeur est conservée). Le client Python expose `SafetyClient.rails`.

Flags de profil : bit 0 qualifié déclaré, bit 1 synthétique de banc. Entrées : ARMED=1, OV=2, RF_PRESENT=4, GATE_IN=8, GATE_OUT=16, RANGE1_ACT=32, RANGE2_ACT=64, PA_REQ=128 (bit ajouté par le micrologiciel : demande PA_PWR_REQ active, ce n'est pas une entrée de la carte). Gammes demandées : bit 0 J1, bit 1 J2, 1=gamme sensible.

Les défauts sont les bits définis dans `include/safety_core.h`. La télémétrie arrive spontanément à 10 Hz et sur demande. Les commandes PC sont sérialisées ; aucune retransmission automatique d’une commande de tir n’est effectuée par l’adaptateur. Les valeurs acoustiques affichées doivent utiliser le même profil que le firmware.

Le protocole détecte les erreurs de transmission et les rejeux simples ; il ne fournit ni chiffrement ni authentification cryptographique d’un hôte hostile.

## Canaux analogiques effectivement câblés

Le MCP3208 U28 est un ADC externe 12 bits à huit voies, avec référence U30 de 3 V. Les codes transmis sont bruts ; la pleine échelle théorique est 4096 codes pour la référence réelle.

- CH0 : RMS J1 incidente, `RMS_J1_BUFFER` via R40.
- CH1 : RMS J2 réfléchie, `RMS_J2_BUFFER` via R41.
- CH2 : seuil haut J1, `V_OV_HI` via R42.
- CH3 : seuil bas J1, `V_OV_LO` via R43.
- CH4 : seuil haut J2, `V_OV2_HI` via R44.
- CH5 : seuil bas J2, `V_OV2_LO` via R45.
- CH6 : rail +5 V divisé par deux et bufferisé par U29C, via R46.
- CH7 : rail +3,3 V divisé par deux et bufferisé par U29D, via R47.

Le client conserve `adc_monitor` dans cet ordre et expose aussi `adc_monitor_counts`, un dictionnaire de codes nommés. La valeur des rails vaut deux fois la tension d'entrée correspondante. Les seuils sont les tensions réellement présentées aux comparateurs, pas seulement les codes envoyés au DAC.

ADC1 interne au STM32 utilise deux voies : PA0/ADC1_IN0 reçoit `Analog1_MCU` depuis le buffer RMS J1 via R136, et PA1/ADC1_IN1 reçoit `Analog2_MCU` depuis le buffer RMS J2 via R137. Le STM32 acquiert nominalement 200 000 paires/s ; le MCP3208 est interrogé à une voie/ms, soit un scan complet nominal de 8 ms. La télémétrie PC est moins fréquente (10 Hz).

Ces ADC numérisent des tensions RMS, des seuils et des alimentations : ils ne numérisent pas la porteuse RF à 517 kHz. Les comparateurs rapides assurent sa surveillance instantanée en matériel.
