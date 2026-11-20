# Checklist de banc : première mise en service de la carte (à faire après fabrication)

À imprimer. Cocher chaque ligne. **Aucune puissance RF avant la fin de la section 4.** Toute mesure hors tolérance : s'arrêter et noter la valeur.
Points de test utiles : TP7 ARMED · TP9 CLEAR_N · TP15 OV_TRIP · TP29 RF2_CMP · TP27/TP28 V_OV2_HI/LO · TP1/TP2 V_OV_HI/LO · TP31 SER_CMD · TP32 SHT_CMD · TP33 TRX_CUT_OK · J10/J11 VRMS J1/J2.

## 0. Avant de brancher
- [ ] Inspection visuelle : pas de pont de soudure (surtout U77, U79, U17), orientation des CI et des diodes, TO-220 des Q2–Q5 montés avec le bon formage de patte centrale.
- [ ] Références commandées = nomenclature actuelle (D7, D8 = BZT52C18 18 V ; Q2–Q5 = IPA60R360P7 ou le 650 V retenu ; R de seuil 0,1 %).
- [ ] Ohmmètre, carte non alimentée : 12 V / GND, 5 V / GND, 3,3 V / GND ne sont pas en court-circuit. Continuité des plans de masse entre deux coins de la carte.
- [ ] Mécanique : Nucleo montée sans contact avec les composants dessous, SMA de bord alignés sur le boîtier, accès aux vis des bornes verticales (J4, J18, J19, J21, J22), bouton SW1 accessible.

## 1. Mise sous tension (aucune charge RF, Nucleo débranchée d'abord)
- [ ] Alimentation de laboratoire 12 V **limitée à 300 mA**, puis monter progressivement.
- [ ] Mesurer +6,5 V (U80), +5 V (U7), +3,3 V (U1), référence 2,5 V : valeurs et ondulation à l'oscilloscope.
- [ ] Rampe de montée du 5 V : oscilloscope sur +5 V, **OV_OK, ARMED, CLEAR_N, PWR5_OK** (déclenchement sur le 5 V), répéter avec plusieurs vitesses (relais / interrupteur lent et rapide). **Attendu : ARMED reste à 0, aucun faux déclenchement mémorisé.** Si OV_OK reste bas après stabilisation, noter la durée.
- [ ] Courant consommé à vide, puis avec Nucleo : comparer à la capacité de U80 (500 mA) et U83/U84/U85.
- [ ] Alimenter par USB seul, par 12 V seul, puis les deux dans les deux ordres : pas d'état intermédiaire bloqué (voir point 13 de `anticipation_problemes_20261106.md`).

## 2. Alimentations isolées des grilles (U87, U90)
- [ ] **Sonde différentielle ou oscilloscope isolé** (la source des MOSFET est flottante : ne pas relier la masse de la sonde à GND).
- [ ] Mesurer la tension de sortie de chaque convertisseur au repos, grilles ouvertes : attendu ≈ 15–18 V, **jamais > 19 V** (limite grille 20 V ; zener 18 V en protection).
- [ ] Idem en commutation (Blanking qui bascule) : pointes grille-source < 19 V.

## 3. Logique de sécurité (sans RF)
- [ ] SW1 (bouton STOP) : STOP_N tombe à 0 ; la carte se désarme.
- [ ] Boucle J18 ouverte : STOP_N à 0. Fermée : retour à 1. Idem J19 (permission du relais statique).
- [ ] Watchdog : arrêter l'envoi de WD par le firmware : WD_OK tombe, CLEAR_N tombe.
- [ ] Armement : séquence complète avec repos de 10 s, SW2, Out, GATE ; vérifier qu'un nouvel appui est exigé après chaque désarmement.
- [ ] TRX_CUT_OK (TP33) : à l'état normal, haut ; forcer artificiellement une incohérence si possible (voir schéma) pour voir CLEAR_N tomber.

## 4. Étage de coupure (sur **charge fictive** 50 Ω, 5–10 W d'abord, jamais le transducteur)
- [ ] **VGS série et VGS dérivation sur le même écran** (sondes différentielles) à la coupure (Blanking qui tombe) : la série doit s'ouvrir **avant** que la dérivation ne ferme (attendu ≥ 150 ns d'écart, simulation).
- [ ] Idem à la remise en service (Blanking qui monte) : la dérivation s'ouvre avant que la série ne ferme (attendu ≥ 100 ns).
- [ ] Pic de tension drain-source des Q2/Q3 à la coupure : monter par paliers de puissance (5 W, 20 W, 50 W, 100 W) ; **à 100 W, comparer à 428 V simulés et au calibre 600 V**.
- [ ] Tension à la borne de sortie (J22) à la remise en service avec ampli actif : comparer à la tension max du transducteur (≈ 270 V simulés).
- [ ] Perte de l'alimentation 5 V pendant l'émission (sur charge fictive, faible puissance) : durée pendant laquelle la voie série reste passante.
- [ ] TVS D4 : température après une série de coupures répétées.

## 5. Détection rapide (avec générateur de signal sur J1/J2 via le coupleur)
- [ ] Câbles : J1 = incident, J2 = réfléchi (étiquettes). Test avec un signal connu : confirmer qu'on ne les a pas inversés (injecter sur J1 seul, lire V_OV_HI/LO et VRMS J1/J2 sur J10/J11).
- [ ] Bruit sur RF_CMP (TP de RF_CMP) au repos, carte alimentée, plans de masse en place : valeur RMS et pointes > 50 mV.
- [ ] Étalonnage CW par gamme (100 W, 10 W, 1 W, 0,1 W) : déclenchement vs consigne ; ajuster `fast_error` du profil (le 15 mV actuel est un exemple). Pour 10 W et 0,1 W, vérifier qu'on peut fonctionner à 90 % de la consigne sans déclenchement.
- [ ] Impulsions de 50 µs : comparer l'énergie mesurée à une référence.
- [ ] Fuite de directivité sur le canal réfléchi à forte puissance incidente (réfléchi faible dominé par le canal incident ?).

## 6. Banc complet et fin
- [ ] Câblage banc : aucune autre liaison PTT/GATE ne contourne la carte ; masse de l'oscilloscope non reliée aux sources flottantes ; fil SHUTDOWN du Tomco coupé volontairement pour voir le comportement.
- [ ] Thermique : boîtier fermé, 10 min à pleine puissance moyenne : températures de U80, U7, U1, Q2–Q5, R174, D4 ; dérive des seuils.
- [ ] GUI / UART : protocole, variante UART, heartbeat à 10 Hz sans trou ; profil qualifié chargé (le profil d'exemple est refusé par le firmware de production).
- [ ] Noter toutes les valeurs mesurées et les confronter aux simulations (`simulation_robustesse_20261106.md`, `simulation_coupure_pire_cas_20261106.md`).
