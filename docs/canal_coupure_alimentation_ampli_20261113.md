# Canal de coupure de l'alimentation de l'amplificateur (contacteur secteur) - 13 novembre 2026

**Statut :** schéma, PCB et firmware modifiés ; J25 est un SMA de bord (même connecteur que J1 et J2) placé sur le bord bas de la carte ; les 2 liaisons U106 vers J25 sont routées, DRC à 0 violation. Rien n'est validé sur banc.

## Objectif

Procédure Tomco : arrêt = RF coupé, puis déblocage/désactivation/shutdown, puis alimentation coupée, puis secteur ; la mise en route est l'inverse.
La carte coupait déjà le RF (gate bloquée, charge fictive, SHUTDOWN). Ce canal ajoute la coupure de l'alimentation de l'amplificateur par un
**contacteur secteur externe**, commandé par la carte. Aucun secteur n'arrive sur la carte.

## Principe (page 7 du schéma, deux groupes)

1. **Conditions de sécurité** : `PA_PWR_REQ` (STM32, PC10, J14 pastille 2) ET `PWR5_OK` (STOP, arrêt d'urgence canal 1, 5 V) ET `WD_OK` (watchdog)
   -> U104 (74LVC1G11). R192 (100 kΩ) maintient `PA_PWR_REQ` bas au démarrage ; C201 découple U104.
2. **Sortie isolée** : sortie de U104 -> R194 (270 Ω) -> LED du photoMOS U106 (AQY212GS, 60 V, isolation environ 1,5 kV) -> contact sec sur le SMA J25
   (conducteur central = COM, masse du connecteur = NO). TP35 : point de test de la commande.
3. **Hors carte** : le contact de J25 est en série avec l'alimentation 24 V de la bobine d'un contacteur 2 pôles 25 A.
   Contacteur retenu : Finder 22.32.0.024.4320 (2 NO, 25 A, bobine 24 V AC/DC, environ 33 à 42 $). **Une diode de roue libre est à poser aux bornes de la bobine**
   (le photoMOS tient 60 V). Carte hors tension, en défaut, ou demande retirée : le contact s'ouvre et le contacteur retombe.

Pas de retard matériel : le contacteur s'ouvre plus de 10 ms après le blanking de la gate et SHUTDOWN (ns à µs), donc le RF est déjà coupé.

Appel de courant de l'ampli (support Tomco) : 25 A à 115 V, 40 A à 230 V, 1 kVA maximum, 110 à 240 V ; le contacteur doit tenir ce pouvoir de fermeture (à vérifier sur la fiche).

## Firmware (firmware/stm32f401)

- Sortie `PA_PWR_REQ` sur **PC10** (broche CN7 1, J14 pastille 2), basse au démarrage.
- Commande **9 PA_POWER** (charge 1 octet : 0 ouvre, 1 ferme) : voir `PROTOCOL.md`. Ouverture toujours acceptée ; fermeture refusée en défaut, pendant un tir, ou sans sortie.
- ESTOP et perte du PC (défaut HOST_LOST) retirent la demande ; elle n'est pas rétablie seule après CLEAR.
- Télémétrie : bit 128 des entrées = demande active (bit ajouté par le firmware, pas une entrée de carte). Client Python : `SafetyClient.pa_power(on)`, clé `pa_power_requested`.
- Vérifié : compilation de toutes les variantes, 11 tests du client Python, audits de ressources et matériel. **Les tests C natifs et l'intégration C/Python n'ont pas pu être exécutés** (le contrôle d'applications de Windows bloque l'exécutable de test, comme noté dans `README.md`). Les nouveaux tests C compilent avec `-Werror` mais n'ont pas tourné.
- `zig objcopy` échoue dans cet environnement (erreur « Unexpected » même avec `--help`) : les fichiers `.bin` de `build/` ont été produits avec un petit convertisseur ELF vers binaire, pas par `build.py`. À refaire avec `build.py` sur la machine de build habituelle.
- Aucun changement de la GUI.

## Points ouverts

- **J25 (SMA de bord 132289)** : choisi car un BNC (environ 16 x 17 mm) ne tenait nulle part sur la carte. Posé sur le bord bas, x = 260,75 mm (zone libre la plus proche de U106), les quatre pastilles de blindage reliées par deux vias et une piste B.Cu. La règle de DRC `SMA_edge_launch_J1_J2_J25` de `board_safety.kicad_dru` autorise le cuivre au bord pour J25 comme pour J1 et J2. Les deux liaisons U106 vers J25 sont routées.
- **Fabrication** : `fabrication/` régénérée le 13/11 après le routage (Gerber, perçage, BOM 105 lignes SMD / 342 pièces, fichier de pose, PDF, DRC 0). `Layer3_5V_3V3_map.pdf` (carte personnalisée) n'a pas été régénérée.
- **U106** : empreinte `SO-4_4.4x3.9mm_P2.54mm` ; le boîtier Panasonic est annoncé 4,3 x 4,4 mm ; vérifier le plan de pose sur la fiche avant commande (`SO-4_4.4x4.3mm_P2.54mm` est plus proche).
- Pouvoir de fermeture du contacteur sur l'appel de 40 A ; stock et prix non vérifiés.
- Deck : `docs/presentation/2026_11_13_tFUSRFSafetyBoardDesign.pptx` (et PDF) mis à jour, avec une slide pour ce canal.

## Fichiers

Schéma : `board_safety/support_nucleo.kicad_sch`. Scripts : `tools/add_pa_power_20261113.py`, `tools/pcb_pa_power_hors_carte_20261113.py`, `tools/bom_pa_power_20261113.py`.
Sauvegardes avant modification : `docs/archives/avant_copie_pa_power_20261113` (carte et fabrication), `docs/archives/avant_firmware_pa_power_20261113` (firmware).
