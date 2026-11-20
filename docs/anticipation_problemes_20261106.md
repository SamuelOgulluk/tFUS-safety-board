# Tri de la liste d'anticipation des problèmes (36 points, 2026-11-06)

Liste produite par une autre IA à partir du schéma, du PCB, du firmware et des simulations. Je n'ai pas revérifié chaque affirmation : « constaté / à vérifier » reprend ses étiquettes. Ici : ce qui a été **corrigé sur la carte**, ce qui demande **ta décision**, ce qui demande **une mesure au banc**.

## Corrigé maintenant (dans `board_safety/`)
| Point | Action |
|---|---|
| 15 — aucun plan de masse | Plans de cuivre GND ajoutés sur F.Cu et B.Cu (liaison pleine sur les pastilles, 0,3 mm d'isolation, bords à 1,2 mm) + 70 vias de couture 0,6/0,3 mm tous les ~9 mm, à > 4 mm des nets HV. DRC : aucun nouveau court-circuit ni isolation, 0 non-routé, parité 0. Les règles HV (1,25 mm) s'appliquent aussi aux plans. |
| 31 — distances HV | Mesure inchangée (min ≈ 1,35 mm, rien sous 1,25 mm). C'est de la géométrie, pas une preuve de tenue sous surtension/humidité : à justifier avec le fabricant / l'usage. |
| 24 — inversion J1/J2 | Les étiquettes sérigraphiées J1 « INCIDENT » et J2 « REFLECTED » existent. L'identification physique du coupleur reste à faire. |

Sauvegarde avant ce changement : `archives/avant_plans_masse_20261106/`.

**Effets à connaître des plans de masse** : ils ajoutent de la capacité vers les nœuds haute impédance de la chaîne de détection ; les valeurs de filtrage simulées ne les incluent pas. À contrôler au banc (gain et bande de la chaîne RF_CMP) avant de fixer les seuils.

## À décider (je n'y ai pas touché : ce sont des choix de conception)
- **1** — La coupure suit `Blanking` (autorisation globale), pas chaque impulsion de l'AWG : l'amortissement entre impulsions n'a donc pas lieu. Est-ce voulu ?
- **2, 3** — U95/U96 ne vérifient pas qu'un interrupteur devient passant à la demande ; U88/U91 ne voient que la grille, pas le RF réellement coupé. Ajouter une détection de défaut = modification de schéma.
- **4** — Fil coupé entre J13 et l'entrée SHUTDOWN du Tomco : R39 peut être isolée, le rappel interne du Tomco (haut) remplace le niveau voulu. Un contrôle de boucle serait à ajouter.
- **5, 6** — Les « 15 V » de U87/U90 (convertisseurs non régulés, très peu chargés) : prévoir une charge minimale ou une zener/clamp selon la mesure ; budget 5 V à refaire avec U83/U84/U80.
- **7, 16, 22** — Délais analogiques série/dérivation, boucle de grille, comportement sans alimentation : à valider par mesure, éventuellement ajouter un recouvrement garanti.
- **17–20** — Surtension de coupure (≈ 417 V simulé sur des composants 600 V, modèle fictif), R174 en impulsion, TVS D4 (171 V) : choix de composants ou de réseau à confirmer avec le transducteur réel.
- **35** — Câblage banc : une autre liaison PTT peut contourner la coupure GATE de la carte.

## À mesurer au banc (rien à changer avant)
5 (tensions U87/U90 au repos / en commutation), 6 et 14 (consommation 5 V réelle, chutes de piste, seuils de surveillance), 7 et 16 (VGS des deux branches, jamais deux conduites ensemble), 13 (séquences USB/12 V), 21 (thermique en boîtier fermé), 23 et 24 (câbles J1/J2 présents et dans le bon sens), 25 (fuite de directivité sur le canal réfléchi), 26 (impulsions réelles de 50 µs), 28 (gain réel de U77), 29 (fréquence émise).

## Côté firmware / procédure (hors carte)
8 (l'AWG doit être au repos avant l'armement), 9 (Nucleo : MCO 8 MHz du ST-LINK, JP5/E5V), 10 (le profil fourni est non qualifié : le refus est normal), 11 (10 s de repos, heartbeat, E-stop fermés, nouvel appui SW2), 12 (intégration GUI), 36 (nomenclatures : vérifier qu'une commande part de la révision actuelle). 34 : ne pas relier la masse d'oscilloscope aux sources flottantes des MOSFET.

## Fabrication / mécanique (30, 32, 33)
- 10 erreurs `copper_edge_clearance` : pastilles des SMA de bord (voulu) ; à signaler au fabricant.
- 14 isolations à 0,15 mm sur U77 et U79 : pas des empreintes ; à vérifier avec les capacités du fabricant.
- 1 trou de 0,2 mm (via thermique sous U17, broche 17) : peut dépasser la limite du fabricant (0,3 mm dans les règles du projet).
- MOSFET TO-220 : formage de la patte centrale ; épaisseur de carte compatible SMA de bord ; hauteur sous la Nucleo ; accès aux bornes verticales : à vérifier sur la carte réelle.
