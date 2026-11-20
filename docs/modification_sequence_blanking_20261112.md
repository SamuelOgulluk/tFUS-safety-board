# Séquence de coupure : blanking d'abord, puis bascule de charge (proposition du 12 novembre 2026)

**Statut : appliqué le 12 novembre 2026.** Sauvegarde avant : `archives/avant_sequence_blanking_20261112/`. Copie de travail : `hv_copie_20261110/l11/`. Contrôles sur le projet : ERC 3 avertissements voulus (masses isolées), DRC 0 violation, 0 non relié, 0 écart avec le schéma.

## Origine

Réponse du support Tomco (Zac, 12/11/2026) : « blank first and then change to a different load, so that the amp is not operating into an open circuit during the switching ». La carte actuelle fait partir le blanking, l'ouverture du série et la fermeture de la charge fictive du même front de `Blanking`, quasiment en même temps.

## Mesures de départ (datasheet Tomco DS006697C)

- GATE : retard à la descente 150 ns, temps de descente 100 ns (RF préalablement coupé) ; le RF tombe à 10 % en 500 ns typiques après le front de GATE dans l'autre mesure indiquée.
- GATE : niveau bas = blanking, niveau haut = déblocage ; secteur 110 à 240 V, 1 kVA maximum.
- Réponse de Zac : SHUTDOWN coupe le RF en environ 2 µs ; appel de courant 25 A à 115 V, 40 A à 230 V ; coupure du secteur possible à tout moment, sans délai.

## Simulation (LTspice, `tools/sim_sequence_blanking_20261112.py`, résultats dans `simulation/ltspice/sequence_blanking_20261112/`)

Modèle : ampli 120 W (Thévenin 50 ohms), enveloppe RF suivant la GATE (deux hypothèses : RF nul à 250 ns, ou à 560 ns), interrupteur série Q2/Q3, dérivation Q4/Q5 + R174, charge fictive Q7/Q8 sur 50 ohms, transducteur. Retard des pilotes 75 ns, seuil des portes 1,65 V : hypothèses, non mesurées.

| Événement (temps après le front de `Blanking`) | Actuel | Proposé |
|---|---|---|
| Coupure : charge fictive fermée | 82 ns (RF encore à 84 à 89 %) | 82 ns (inchangé) |
| Coupure : série ouvert | 92 ns (RF encore à 79 à 87 %) | **1136 ns (RF à 0 %)** |
| Coupure : dérivation fermée | 310 ns | 1606 ns |
| Reprise : dérivation ouverte | 96 ns | 98 ns |
| Reprise : série fermé | 306 ns | 1118 ns |
| Reprise : charge fictive ouverte | 784 ns | 1616 ns |
| Fenêtre « circuit ouvert avec RF » | 0 ns | 0 ns |
| Chevauchement série / dérivation | 0 ns | 0 ns |
| Pic de tension au nœud de l'ampli | 25 à 49 V (coupure), 131 V (reprise) | 30 à 37 V (coupure), 145 V (reprise) |

Constat sur la carte actuelle : la charge fictive se ferme seulement 10 ns avant l'ouverture du série, avec le RF encore présent. Cette marge est trop faible pour être garantie avec les tolérances réelles ; l'ordre pourrait s'inverser et laisser la sortie de l'ampli en circuit ouvert.

Avec la proposition, l'ampli est toujours chargé : la charge fictive se ferme en premier, le transducteur n'est déconnecté qu'après la disparition du RF, la dérivation se ferme ensuite, et à la reprise la charge fictive ne s'ouvre qu'environ 500 ns après la fermeture du série.

## Modifications proposées (valeurs de composants uniquement, aucun nouveau routage)

| Repère | Actuel | Proposé | Effet |
|---|---|---|---|
| D5 (BAT54, SOD-323) | monté | **non monté (DNP)** | supprime l'ouverture rapide du série : le retard de l'ouverture suit R183 × C182 |
| C182 | 330 pF | **1,5 nF**, C0G 50 V 0603, KEMET C0603C152J5GACTU | ouverture et fermeture du série retardées d'environ 1,1 µs |
| C184 | 330 pF | **2,2 nF**, C0G 50 V 0603, KEMET C0603C222J5GACTU | fermeture de la dérivation retardée d'environ 1,6 µs (après l'ouverture du série) |
| C198 | 1 nF | **2,2 nF**, même référence que C184 | ouverture de la charge fictive à la reprise retardée d'environ 1,6 µs (après la fermeture du série) |

Inchangés : D6 et D12 restent montés (dérivation qui s'ouvre vite à la reprise, charge fictive qui se ferme vite à la coupure). Références vérifiées en ligne le 12/11/2026 (distributeurs RS et DigiKey) ; stock et délais non vérifiés.

## Conséquences

- L'interrupteur série reste passant environ 1,1 µs après `Blanking`, au lieu de 0,09 µs. Le RF de l'ampli s'éteint de lui-même en 0,25 à 0,56 µs ; l'ouverture du série ne protège plus que d'un ampli qui n'obéirait pas à la GATE. Dans ce cas (pire cas de `simulation_coupure_transducteur_20261104.md`), le temps équivalent à pleine puissance passerait d'environ 2,2 µs à environ 3,3 µs : estimation par addition, non simulée. L'effet sur MI et ISPPA est nul (ce sont des pics), l'effet sur ISPTA reste très faible d'après les marges de ce document.
- La charge fictive se ferme toujours tout de suite, en parallèle du transducteur, alors que le RF décroît encore : l'ampli voit brièvement environ 25 ohms au lieu de 50. Ce n'est pas un circuit ouvert, mais ce n'est pas non plus « bloquer d'abord, puis changer de charge ». Pour retarder aussi la fermeture de la charge fictive, il faudrait un retard asymétrique (rapide à la reprise, lent à la coupure) sur chaque branche, ce qui demande des composants supplémentaires. Non retenu.
- Le contrôle `TRX_CUT_OK` (filtre d'environ 200 µs) n'est pas affecté.

## Vérifications faites sur la copie

- ERC : mêmes 3 avertissements `ground_pin_not_ground` qu'avant (masses isolées voulues).
- DRC avec comparaison au schéma : 0 violation, 0 non relié, 0 écart.

## À mesurer au banc avant de s'y fier

1. Délai réel entre le front de GATE et la disparition du RF à la sortie du Tomco.
2. Instants de fermeture de la charge fictive et d'ouverture du série (deux sondes différentielles sur les grilles, comme dans `checklist_banc_20261106.md`).
3. Tension au nœud de sortie de l'ampli pendant la coupure et la reprise.

## Ce qui a été fait à l'application

- `coupure_transducteur.kicad_sch` : C182 = 1,5 nF, C184 et C198 = 2,2 nF, D5 marqué non monté.
- `board_safety.kicad_pcb` : mêmes valeurs, D5 non monté et ses pastilles sans pâte à braser (aucune piste, aucun via, aucun composant déplacé).
- BOM du fabricant régénéré : 101 lignes, 331 pièces CMS (D5 retiré ; C182 en 1,5 nF ; C184 et C198 en 2,2 nF). Gerber, perçage, netlist IPC, fichier de pose (sans D5), rapport DRC, PDF du schéma et plan d'assemblage régénérés dans `fabrication_PCBUniverse_20261110/` et dans l'envoi minimal ; zips refaits.
- Deck : texte des slides 2, 3, 4, 14 et 16 mis à jour (délais), diagrammes `functional_*.drawio` et leurs PDF régénérés.
- Non fait : mesures au banc (voir ci-dessus) ; les slides de schémas 6 à 14 montrent des images de pages inchangées (les valeurs de C182, C184, C198 n'y apparaissent pas).
