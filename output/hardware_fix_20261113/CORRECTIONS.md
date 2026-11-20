# Corrections matérielles et vérifications — 13 novembre 2026

Le schéma et le PCB ont été modifiés. La logique de retour des grilles est corrigée, mais la carte ne peut pas encore être déclarée entièrement validée. Trois lacunes de couverture sont explicitement reproduites par les essais.

## Modifications appliquées

| Références | Avant | Maintenant | Effet recherché |
|---|---|---|---|
| U95, U96 | 74LVC1G32, OU | 74LVC1G86, XOR | Contrôler les états ON **et** OFF du série et de la dérivation |
| R176, R180, R188 | 100 kΩ | 10 kΩ | Renforcer la décharge passive des trois grilles si un driver devient flottant |
| R186 | Numérotation des deux bornes inversée entre schéma et PCB | Symbole tourné de 180° | Rétablir la correspondance sans modifier le circuit d’une résistance symétrique |
| Plans de cuivre | Remplissages périmés : six violations DRC | Remplissages recalculés | Retrouver les espacements imposés sans réduire les règles |

Les deux références logiques sont compatibles broche à broche en SOT-23-5 : A=1, B=2, GND=3, Y=4, VCC=5. Les symboles XOR et les champs de composants sont synchronisés avec le PCB. La comparaison avant/après vérifie exactement cinq changements de valeur ; les ensembles de connexions sont conservés, à la permutation des bornes de R186 près. Aucun placement, pad, net de pad, segment de piste ou via n’a été déplacé.

La relation corrigée est `XOR(retour_N, commande_ON)=1` si l’état de grille correspond à la commande. Elle observe la tension de grille et ne démontre pas l’ouverture drain-source du MOSFET.

## Résultats du circuit complet

Quinze scénarios ont été terminés dans LTspice, sans relâchement des tolérances. Les 80 contrôles vérifient aussi les lacunes attendues ; ce nombre ne signifie pas que toutes les pannes sont couvertes. La régression des neuf scénarios initiaux passe également ses 39 contrôles.

| Situation | Résultat dans le modèle final |
|---|---|
| Démarrage sans ARM | GATE basse |
| Nominal armé | GATE continûment haute entre 271 et 281 ms |
| STOP puis relâchement, watchdog absent, dépassement J1/J2, perte 12 V, retrait de configuration, changement de gamme | Émission inhibée ; bouton ARM maintenu ne provoquant pas de réarmement automatique |
| Alimentation dérivation absente avant tir, ou trois alimentations isolées absentes | Émission inhibée |
| Alimentation série perdue pendant un tir | GATE coupée après 214.6 µs pour cette injection ; délai non qualifié sur carte |
| Alimentation série déjà absente avant tir | **Couverture partielle** : brève autorisation avant effacement du verrou par le retour de grille |
| Alimentation dérivation perdue pendant un tir | **Couverture partielle** : panne invisible tant que la dérivation est commandée OFF ; détectée lorsqu’ON est demandé |
| Alimentation charge fictive absente | **Non couvert** : pas de retour d’état sur ce troisième interrupteur |

![Comportement corrigé](comportement_corrige.png)

Les améliorations du modèle incluent l’UVLO nominal du STGAP2S à 9,1/8,4 V, son minimum logique de 3,1 V, la consommation supposée des drivers et le report de l’énergie fournie aux grilles sur leurs rails isolés. Le modèle ne compte plus la décharge du condensateur secondaire d’un convertisseur défaillant comme une puissance absorbée au primaire. Les simulations antérieures affectées par cet artefact sont archivées et exclues du bilan.

Les modèles restent fonctionnels : délais, CTR, seuils Schmitt, rendement des convertisseurs et certains courants sont des hypothèses. L’ADL5511 est notamment encore modélisé à courant constant, ce qui ne représente pas sa consommation à tous les niveaux RF. Les résistances de charge représentant les auxiliaires et la Nucleo ne constituent pas un budget de courant réel.

## Bruit : filtres comparés, aucune protection affaiblie

Quarante-huit essais ciblent R10, sa capacité d’entrée et le modèle fournisseur du comparateur. L’amplitude connue à RF_BUF remplace l’OPA dans ce banc ciblé. Fréquences : 517 kHz et 2 MHz ; plafonds d’exemple : 100 W et 0,1 W ; niveau normal 80 %, dépassement 105 %, impulsion de bruit 50 mV/20 ns avant R10. La capacité parasite initiale de 12 pF et la calibration restent hypothétiques.

| Capacité ajoutée | Dépassements réels manqués | Déclenchements sous impulsion de bruit à faible puissance | Décision |
|---|---:|---:|---|
| 0 pF | 0 sur 4 | 2 sur 4 | Aucune amélioration suffisante démontrée |
| 22 pF | 0 sur 4 | 2 sur 4 | Aucune amélioration suffisante démontrée |
| 47 pF | 2 sur 4 | 1 sur 4 | Rejeté : masque des dépassements à 2 MHz |
| 100 pF | 2 sur 4 | 0 sur 4 | Rejeté : masque des dépassements à 2 MHz |

Les cas sans impulsion restent sans déclenchement à 80 % du plafond dans ce banc. L’absence de faux déclenchement pour tout bruit n’est pas démontrée. Les capacités et seuils de la carte sont conservés : aucun seuil n’a été relevé pour faire passer les essais.

## HT et reprise RF

Quarante-huit essais supplémentaires utilisent les nouvelles résistances de grille de 10 kΩ, une source de 120 W, quatre fréquences et quatre phases, avec un retard de reprise de 0 / 3,4 / 13 µs. La charge résonante et son adaptation sont fictives. Le nœud `nl` se situe derrière cette adaptation ; il ne doit pas être confondu avec le connecteur J22.

| Retard de reprise RF étudié | VDS série maximal | Pic au nœud résonant `nl` après reprise |
|---|---:|---:|
| 0 µs | 276.3 V | 262.4 V |
| 3.4 µs | 208.2 V | 268.3 V |
| 13 µs | 208.2 V | 266.8 V |

Un retard réduit le VDS maximal dans ce modèle, mais ne supprime pas le pic de tension du transducteur fictif. **Aucun retard supplémentaire n’est intégré dans le PCB actuel.** Son ajout doit conserver la coupure immédiate de GATE et attendre la mise en place de la charge ; un simple retard logiciel ne répond pas à cette exigence.

## Points toujours ouverts et correction requise

| Point | Travail restant | Ce qui empêche de le déclarer clos |
|---|---|---|
| Couverture de la charge fictive | Ajouter un retour isolé et l’intégrer au contrôle de cohérence | Nouvelle fonction matérielle et routage nécessaires |
| Perte d’alimentation alors que l’interrupteur est OFF | Superviser les rails isolés indépendamment de la commande de grille | Retour de grille seul insuffisant |
| Autorisation initiale RF | Qualifier matériellement la reprise après préparation des interrupteurs et validation des retours | Autorisation initiale brève reproduite en cas de panne série préalable ; délais Tomco réels non mesurés |
| Court-circuit drain-source | Prévoir une mesure de conduction/tension appropriée ou un dispositif indépendant | Le retour optique de grille ne détecte pas cette panne |
| Budget et thermique | Mesurer/documenter les maxima, inrush, Nucleo/USB/E5V, ADL5511 sous RF et trois RECOM | Pas de valeurs maximales complètes ni de températures |
| Tension isolée à faible charge | Caractériser ou remplacer par une alimentation régulée adaptée aux contraintes d’isolement | 17 V n’est pas une borne constructeur garantie ; spécifications RECOM potentiellement non tenues sous 10 % de charge |
| Seuils et bruit réels | Étalonner J1/J2, deux gammes, fréquence, incertitudes et couplages parasites | Profil d’exemple non qualifié |
| Tenue du transducteur et amortissement | Obtenir impédance et tension admissible réelles, spécification impulsionnelle de R174 et de la charge fictive | Ces limites ne sont pas déductibles du modèle de charge fictif |

## Fichiers de référence

- `schema_corrige.pdf` : huit pages du schéma KiCad actuel ; aperçu de la feuille de coupure vérifié.
- `change_manifest.json`, `before/`, `before_netlist.xml`, `final_netlist.xml` : sauvegarde et traçabilité du changement.
- `drc_final.json` : zéro violation, zéro liaison non raccordée, zéro écart schéma/PCB.
- `erc_final.json` : zéro erreur ; trois avertissements de masse isolée vérifiés (U86/U89/U99). Les masses isolées ne sont pas reliées artificiellement à GND.
- `feedback_verification.json`, `filter_comparison.json`, `restart_comparison.json` : résultats détaillés.
- `simulation/ltspice/carte_fonctionnelle/carte_entiere.asc` : schéma LTspice complet actualisé ; `feedback_fix_20261113/feedback_checked.net` : banc final complet.
- `docs/documentation_carte/Documentation_carte_RF_Safety.html` : texte actualisé. Le PDF explicatif de 108 pages produit auparavant reste une édition antérieure aux changements de grilles ; utiliser le schéma actuel pour les composants.

Sources constructeur : [TI XOR](https://www.ti.com/lit/ds/symlink/sn74lvc1g86.pdf), [TI OR remplacé](https://www.ti.com/lit/ds/symlink/sn74lvc1g32.pdf), [STGAP2S](https://www.st.com/resource/en/datasheet/stgap2s.pdf), [RECOM](https://recom-power.com/pdf/Econoline/RxxP2xx.pdf), [ADL5511](https://www.analog.com/media/en/technical-documentation/data-sheets/adl5511.pdf).
