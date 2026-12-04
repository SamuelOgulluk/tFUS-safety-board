# Simulation du firmware (24 novembre 2026)

Le **binaire réel** (`build/production` ou `build/bench`) est exécuté instruction par instruction dans l'émulateur Unicorn (Cortex-M4), avec des modèles de périphériques : horloge TIM5, GPIO, ADC injecté, DMA par demi-blocs de 500 µs, SPI (DAC80504 et MCP3208), USART à 115 200 bauds, TIM4 (TR et GATE), échéance de tir TIM5, watchdog. Les interruptions sont injectées aux frontières de blocs avec leurs priorités. Le temps vient d'un modèle de cycles (1 cycle par instruction, 2 par accès mémoire, 14 par division ou racine, 3 par branchement), donc c'est une estimation à ± 30 %, pas une mesure sur carte.

Dépendances : `pip install unicorn capstone pyelftools`. Les chemins en tête de `fwemu.py` (`S`, `FW`) sont à adapter.

| Fichier | Rôle |
|---|---|
| `fwemu.py` | émulateur + périphériques |
| `scen.py` | hôte virtuel (trames, ACK, poke de l'historique) |
| `s1.py` | repos (charge, latence ADC, trafic UART) |
| `s2.py` | configuration, armement, tir de 100 ms |
| `s3.py` | rafales du signal TR (`python s3.py 20 5 3 1 0.3`) |
| `s4.py` | inondation par l'hôte (STATUS, octets aléatoires, commandes invalides) |
| `s5.py` | configuration à dix phases différentes |
| `fuzz.c` | fuzz structuré du cœur, du protocole et de l'application, sous UBSan |
| `s6.py` | vérifie que les nouvelles protections se déclenchent |

## Défauts trouvés par la simulation (avant correctifs)

1. **Les flottants sont logiciels.** Le compilateur ignore `-mfpu=fpv4-sp-d16` (Zig veut `-mcpu=cortex_m4+vfp4d16sp`). Aucune instruction VFP n'est générée : tout passe par `__aeabi_fmul/fadd/fdiv`. Avec un profil valide, une boucle de traitement ADC prend **2,75 ms pour 0,5 ms de budget** : `ADC_OVERRUN` permanent, aucun tir possible. La version de production actuelle ne le voit pas parce que son profil d'exemple est refusé et saute ce calcul.
2. **Démarrage en défaut.** L'ADC et le DMA démarrent dans `board_init()`, puis `fw_init()` met 2,9 ms (memset octet par octet de 42 Ko). Le premier bloc n'est pas consommé à temps : la carte démarre en `FAULT` (`ADC_OVERRUN`, `TIMING`) et demande un CLEAR à chaque mise sous tension.
3. **Rafale de TR : défaut `UART` à partir d'un TR de 3 ms.** Chaque TR émet 38 octets en continu, la liaison en écoule 11 520 par seconde. Le tampon d'émission (512 o) est saturé et le premier STATUS qui ne rentre pas verrouille `F_UART`. Sans problème à 5 ms (85 % de la liaison).
4. **Le tampon d'émission de 512 o est juste** : un instant où STATUS, CONDITIONS, RAILS, DETECT et un ACK tombent ensemble pèse environ 400 o. Défaut à 20 requêtes STATUS par seconde dans un cas de phase défavorable.
5. **Un hôte trop bavard coupe l'émission** : plus de ~50 STATUS par seconde, ou des trames invalides à plein débit (la réponse ERROR fait 38 o pour 18 o reçus). C'est le comportement de sécurité voulu, mais le GUI doit rester sous ~50 requêtes par seconde.
6. **`fw_configure` bloque 550 µs** (programmation du DAC en SPI), au-dessus des 500 µs du budget ADC : environ 1 configuration sur 10 donne un `ADC_OVERRUN` parasite selon la phase.

Ce qui tient : pas de plantage ni de sortie hors limite dans les scénarios simulés ; pile maximale mesurée 560 o (8 Ko réservés) ; watchdog externe servi toutes les 4 ms ; 30 millions de pas de fuzz (6 graines, 190 000 pas en `FIRING`, horloge qui déborde) sans violation d'invariant ni comportement indéfini ; une seconde d'octets aléatoires à plein débit (11 520 o/s) sans défaut ni ralentissement de la boucle.

## Correctifs appliqués et vérification (mêmes scénarios, firmware corrigé)

Les correctifs des points 1 à 6 sont dans le firmware (détail dans `../README.md`, section « Protections logicielles et correctifs de charge »).

| Mesure | Avant | Après |
|---|---|---|
| Traitement d'un bloc ADC (profil valide) | 2,75 ms pour 0,5 ms de budget | environ 25 % du temps CPU |
| Latence ADC maximale (repos / tir) | 984 µs (défaut permanent) | 150 µs / 268 µs |
| État après démarrage | `FAULT` (`ADC_OVERRUN`, `TIMING`) | `BOOT`, sans défaut |
| Rafale de TR à 3 ms et 0,3 ms | défaut `UART` en moins de 0,3 s | aucun défaut (rapports en trop comptés dans `dropped`) |
| `fw_configure`, itération la plus longue | 551 µs, 1 échec sur 10 phases | 276 µs, 0 échec sur 10 phases |
| Cycle configuration, armement, tir de 100 ms | défaut | `SAFE`, `PREPARING`, `WAIT_ACK`, `READY`, `FIRING`, `SAFE` sans défaut |

`s6.py` vérifie sur le binaire que les nouvelles protections se déclenchent : garde de pile écrasée (`F_STACK`), démarrage après un reset du watchdog (`F_RESET`), donnée critique altérée après configuration (`F_INTEGRITY`).

Les tests natifs (100 423 assertions) et le fuzz de 20 millions de pas passent aussi. Reste vrai : rien de ceci n'a été mesuré sur une vraie carte.
