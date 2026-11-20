# Coupure transducteur — nouvelle feuille KiCad (4 novembre 2026)

Feuille `board_safety/coupure_transducteur.kicad_sch` (page 8, « TRANSDUCER CUT-OFF »). Elle coupe le RF entre l'ampli et le transducteur à partir du net `Blanking` existant. Schéma fonctionnel : [schema_fonctionnel_20261104.svg](schemas/schema_fonctionnel_20261104.svg).

## Principe

- **Interrupteur série** : Q2/Q3, deux MOSFET IPD60R360P7 (600 V) tête-bêche (sources communes), dans le domaine 50 Ω, avant le réseau LC. Ouvert par défaut.
- **Dérivation amortie** : Q4/Q5 (même montage) + R174 4,7 Ω / 3 W, de la ligne vers GND. Elle se ferme après l'ouverture du série et absorbe l'énergie stockée du réseau LC et du transducteur.
- **Pilotes isolés** : U86 (série) et U89 (dérivation), STGAP2SCM, chacun avec son DC-DC isolé 5 V → 15 V (U87, U90). Le retour de chaque DC-DC est la source commune des MOSFET.
- **Délais** : `Blanking` → R183/D5/C182 → U93 → `SER_CMD` (s'ouvre vite, se ferme tard). `/Blanking` (U92) → R184/D6/C184 → U94 → `SHT_CMD`. Valeur de départ environ 0,2 à 0,3 µs ; à régler au banc pour que les deux ne conduisent jamais ensemble.
- **Contrôle d'état** : optocoupleurs U88/U91 lisent la grille de chaque interrupteur. U95/U96/U97 détectent « série passant alors que Blanking = 0 » ou « dérivation passante alors que Blanking = 1 ». R185/C189 (environ 200 µs) filtrent les transitions, U98 sort `TRX_CUT_OK`.
- **Pas de relais de secours** (décision du 4 novembre 2026 : coût trop élevé). Q6, R186, R187, J23 et D7 ont été retirés de la feuille. Il n'y a donc plus de seconde coupure mécanique sur la voie RF.

## Modifications des fichiers existants

- `interverrouillage.kicad_sch` : la huitième entrée de U74 (pin 6), qui était fixée à +3,3 V, est maintenant `TRX_CUT_OK`. `CLEAR_N` inclut donc le contrôle d'état de l'interrupteur.
- `board_safety.kicad_sch` : bloc de feuille ajouté (page 8).
- `Safety.kicad_sym` : symbole `DCDC_ISO` (RECOM R05P215S/P) ajouté ; `Safety.pretty/` et `fp-lib-table` : empreinte du RECOM.
- Sauvegardes avant modification : `archives/avant_coupure_transducteur_20261104/`. Script : `tools/add_coupure_transducteur_20261104.py` (ne pas relancer sans restaurer ces sauvegardes).

## Vérifications faites

ERC KiCad 10 sur le projet complet : 0 violation sur les sept feuilles existantes ; sur la nouvelle, 2 avertissements attendus (`GNDISO` des deux pilotes n'est pas GND : c'est la référence isolée). Pas de court-circuit de labels (contrôle géométrique). Non fait : relecture visuelle de la mise en page dans KiCad, simulation, PCB.

## Composants retenus (plus aucun « TBD »)

Sur la voie à 140 V (jusqu'à environ 220 V crête), tout est en trous traversants, avec des pas suffisants (modification du 4 novembre 2026).

| Fonction | Référence | Empreinte KiCad | Pas / dimensions |
|---|---|---|---|
| Q2 à Q5 (série et dérivation) | **Infineon IPA60R360P7**, 600 V, TO-220 FullPAK (même puce que l'IPD60R360P7, languette isolée) | `Safety:TO-220F-3_Vertical_Staggered_HV` (créée le 4 novembre 2026) | Pastilles rondes de 1,5 mm, perçage 1,2 mm. Broches 1 et 3 au pas de 5,08 mm, **broche 2 (drain) décalée de 3,81 mm** vers l'extérieur : environ 3,1 mm entre pastilles. G=1, D=2, S=3. **La broche 2 doit être pliée en quinconce à l'assemblage** |
| D4 | **1.5KE200CA** (TVS bidirectionnelle, VRWM 171 V, DO-201AD) | `Diode_THT:D_DO-201AD_P15.24mm_Horizontal` | pas 15,24 mm, pastilles 3,2 mm, perçage 1,6 mm |
| R174 | 4,7 Ω, 2 W, 1 %, axiale 11,9 × 4,5 mm | `Resistor_THT:R_Axial_DIN0414_L11.9mm_D4.5mm_P15.24mm_Horizontal` | pas 15,24 mm, pastilles 2,4 mm, perçage 1,2 mm |
| J21, J22 | **Phoenix MKDS 3/ 2-5,08** (bornier à vis, fil jusqu'à 2,5 mm²) | `TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-3-2-5.08_1x02_P5.08mm_Horizontal` | pas 5,08 mm, pastilles 2,6 mm, perçage 1,3 mm : 2,5 mm de cuivre à cuivre. 1 = signal, 2 = masse |
| U86, U89 | ST **STGAP2SCM**, SO-8 | `Package_SO:SOIC-8_3.9x4.9mm_P1.27mm` | Pilote isolé 4 A, pin CLAMP Miller, grille jusqu'à 26 V |
| U87, U90 | RECOM **R05P215S/P**, SIP7 | `Safety:RECOM_R05P2_SIP7` | 5 V → 15 V, 2 W, 133 mA, 6,4 kVDC |
| U88, U91 | TLP291 | SOIC-4 | Retour d'état par optocoupleur |
| Logique | 74LVC1G14, 74LVC1G17 ×3, 74LVC1G32 ×2, 74LVC1G08 | SOT-23-5 | Déjà dans les bibliothèques KiCad |

Les valeurs de tension et de courant du bornier, de la TVS (VRWM 171 V) et du MOSFET en boîtier TO-220F sont à confirmer sur les fiches avant commande. Le brochage du TO-220F (G, D, S) suit la convention Infineon, non relue sur la fiche.

**Dégagements** : la broche du drain est pliée en quinconce (décalage de 3,81 mm) et les pastilles font 1,5 mm : environ 3,1 mm entre pastilles, au-dessus des 2,5 mm de la règle IPC-2221 pour 301 à 500 V sur carte non vernie (à confirmer avec la norme applicable). Garder 2,5 mm minimum vers tout autre conducteur sur ces nets. Le détail de l'empreinte est dans `tools/make_fp_to220f_staggered_20261104.py`.

## Vérification des empreintes THT (4 novembre 2026, sur les fiches constructeur)

Fiches lues, copiées dans `references/datasheets_tht_20261104/` : Infineon IPA60R360P7 (Rev. 2.3), Phoenix MKDS 3/ 2-5,08 (1711725), Vishay 1.5KE (document 88301, même série que le Littelfuse).

| Pièce | Confirmé sur la fiche | Empreinte KiCad |
|---|---|---|
| **IPA60R360P7** (TO-220 FullPAK) | Brochage : **1 = grille, 2 = drain, 3 = source** (diode ESD intégrée grille-source). Pas des broches 2,54 mm. Corps environ 15,7 à 16,2 × 10,0 à 10,7 mm, longueur de broche 12,8 à 13,8 mm, épaisseur de broche 0,40 à 0,63 mm, trou de fixation 3,0 à 3,3 mm, vis M2,5 (50 Ncm). V(BR)DSS ≥ 600 V (650 V à Tj max), ID 9 A à 25 °C et 6 A à 100 °C, impulsion 26 A, Ptot 22 W, VGS ±20 V statique (±30 V dynamique), VGS(th) 3 à 4 V, RDS(on) 0,30 Ω typ. / 0,36 Ω max à 25 °C et 0,70 Ω typ. à 150 °C. Ciss 555 pF, Coss 10 pF, Co(er) 20 pF, Co(tr) 214 pF (à 400 V) | `TO-220F-3_Vertical` : pastilles 1, 2, 3 = G, D, S au pas 2,54 mm. Conforme |
| **Bornier MKDS 3/ 2-5,08** | Pas 5,08 mm, broche 0,9 × 0,9 mm, **trou 1,3 mm**, 24 A, tension nominale 250 V (surtension nominale 4 kV), fil rigide 0,2 à 4 mm², souple 0,2 à 2,5 mm², vis M3 (0,5 Nm). Cotes du corps : dessin non lisible | `MKDS-3-2-5.08` : pas et trou conformes |
| **TVS 1.5KE200CA** (Vishay, série bidirectionnelle suffixe CA) | VWM 171 V, VBR 190 à 210 V à 1 mA. Boîtier : corps Ø 4,8 à 5,3 mm × 7,2 à 9,5 mm, fil Ø 0,96 à 1,07 mm. Écrêtage 274 V à 5,5 A (fiches distributeurs) | `D_DO-201AD_P15.24mm` : pas 15,24 mm, perçage 1,6 mm (large pour un fil de 1,07 mm) |

Aucune empreinte n'a dû être changée. Points relevés par la lecture :

- **Dégagement sur le TO-220F** : la fiche ne donne pas de ligne de fuite entre broches. Le pas est de 2,54 mm, donc 0,6 mm entre pastilles.
- **Échauffement** : la fiche donne 22 W pour Ptot à 25 °C de boîtier. À 120 W adapté (environ 0,7 W par MOSFET à froid), prévoir une surface de cuivre ou un petit dissipateur : RDS(on) double à chaud.
- **Marge de tension** : V(BR)DSS minimal de 600 V. Les 417 V du pire cas simulé laissent 1,44× de marge.
- **Tension de grille** : VGS statique à ±20 V maximum. Le DC-DC non régulé peut monter vers 17 V à vide : conforme, avec peu de marge.
- **Bornier** : la fiche donne 250 V nominaux (efficaces) pour 155 V efficaces visés. Les cotes du corps sont dans un dessin non lisible : à contrôler sur le PDF.

## Comparaison des MOSFET

Critères : tenue en tension (200 V crête en pire cas de charge ouverte), faible capacité de sortie (fuite RF à 2 MHz), faible charge de grille, boîtier CMS, disponibilité.

| | IPD60R360P7 (retenu) | FCD360N65S3R0 | C3M0280090J (SiC) |
|---|---|---|---|
| Fabricant | Infineon | onsemi | Wolfspeed |
| Tension / courant | 600 V / 9 A (Tc) | 650 V / 10 A (Tc) | 900 V / 11 A |
| Rds(on) max | 360 mΩ (2,7 A, 10 V) | 360 mΩ (5 A, 10 V) | 280 mΩ |
| Qg | 13 nC | 18 nC | non vérifié |
| Ciss | 555 pF | 730 pF | non vérifié |
| Prix DigiKey (1 pc) | 2,15 USD | 3,14 EUR | n/a |
| Stock / état | environ 30 000, actif | environ 2 900, délai 32 semaines | **obsolète** chez Wolfspeed |

Choix : **IPD60R360P7** (puce), repris en **IPA60R360P7** (TO-220F) sur la carte pour la voie à 140 V. Charge de grille et Ciss les plus faibles (commutation plus rapide, pilote moins sollicité), prix le plus bas, très bon stock, 600 V pour 200 V de pire cas. Le FCD360N65S3R0 est une alternative électrique équivalente (empreinte identique) si le stock Infineon manquait. Le SiC est écarté : obsolète, boîtier D2PAK-7 différent, tension de grille de 15 V défavorable.

À vérifier avant commande (non lu sur la fiche) : Coss et Co(er) du IPD60R360P7 (une recherche indique Coss 10 pF à 400 V, Co(er) environ 20 pF, non confirmé sur la fiche constructeur), brochage grille/drain/source du boîtier (G = 1, D = languette, S = 3, conforme à l'empreinte TO-252-2), et la valeur exacte des capacités à faible tension, qui fixe la fuite RF à l'état ouvert.

## Points de vigilance

1. **Échauffement** : à 100 W adapté, environ 0,7 W par MOSFET à Rds(on) max et à froid, davantage à chaud ou avec une désadaptation. Prévoir au moins 2 cm² de cuivre sous la languette de chaque MOSFET.
2. **DC-DC non régulé** : sa sortie à vide peut monter vers 17 V. C'est compatible avec le STGAP2SCM (26 V) et avec la grille du IPD60R360P7 (±20 V), mais ne pas changer de MOSFET sans revérifier ce point.
3. **Approvisionnement du RECOM** : un revendeur annonce peu de stock et 26 semaines de délai. Vérifier chez Mouser, DigiKey ou RECOM avant de figer la commande.
4. **TVS** : VRWM 170 V. À 120 W adapté la crête est d'environ 110 V, et environ 165 V avec VSWR 2:1. La marge est faible : si le banc montre un déclenchement en fonctionnement normal, la déplacer côté ampli ou la retirer.
5. **Pas de relais de secours** : un MOSFET série claqué en court-circuit n'est plus couvert (voir la note de simulation). Si le besoin revient, un relais de puissance ordinaire (Omron G5Q-1A, environ 1 à 2 USD, contact 10 A) suffit à ces fréquences, à condition de vérifier la tenue en tension du contact ouvert (environ 220 V crête).

## Limites à connaître

- Le contrôle d'état lit la **grille**, pas le drain : un MOSFET claqué en court-circuit n'est pas détecté. Rien ne couvre ce cas depuis le retrait du relais de secours.
- Si le série reste passant alors que la dérivation se ferme, l'ampli voit la dérivation (4,7 Ω) comme charge. Le chevauchement doit être exclu au banc.
- Pas de retour « ouvert par défaut » si le +3,3 V est perdu : la dérivation ne se ferme pas.
- **Si l'étage n'est pas monté**, `TRX_CUT_OK` flotte et la carte ne peut pas s'armer. Pour un prototype sans cet étage, remettre le label `+3.3V` sur la pin 6 de U74.
- Le contrôle d'état est un diagnostic filtré (environ 200 µs), pas la coupure rapide.
- La tenue de l'ampli à la charge ouverte reste à confirmer par Tomco (sinon prévoir la charge 50 Ω de dérivation côté ampli).
- Le guide illustré et la nomenclature d'achat ne sont pas régénérés (`python tools/update_guide.py` à lancer après relecture dans KiCad).
