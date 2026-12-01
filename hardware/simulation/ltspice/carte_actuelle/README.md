# Carte actuelle dans LTspice

Ouvrir **carte_entiere.asc** dans LTspice. Garder tous les fichiers de ce dossier ensemble : les symboles `.asy`, `parts.lib`, `stimulus.inc` et `models/` sont necessaires.

Le schema contient les **414 reperes des 8 feuilles KiCad**, extraits de la netlist du 13 novembre 2026. Les connexions se font par etiquettes de nets identiques. Les resistances et condensateurs ont des symboles natifs ; les circuits integres et autres composants sont des blocs a broches numerotees. Les fichiers `01_feuille.asc` a `08_feuille.asc` sont des vues detaillees partielles, sans banc de simulation autonome. Utiliser le zoom et la recherche de composant dans la vue complete.

`source_netlist.xml` conserve l'export KiCad de reference. `manifest.json` conserve les empreintes des sources et la correspondance des noms de nets. `coverage.csv` precise pour CHAQUE repere le modele et ses limites. D5 est visible mais non montee, conformement au KiCad actuel. Les schemas et le PCB d'origine ne sont pas modifies.

## Ce que Run execute

Un essai de demarrage de 2 ms, rampe d'entree 0 a 12 V en 1 ms, sans emission RF, boucles d'urgence fermees, charges de banc de 50 ohms. Le bouton ARM n'est pas presse. La presence du schema complet ne signifie pas qu'un scenario d'emission est deja qualifie.

Modifier `stimulus.inc` pour les sources externes, l'alimentation et les boutons. Le STM32 est un environnement externe, PAS un coeur CPU executant le firmware. Les connecteurs Nucleo sont conserves avec toutes les broches ; aucun composant interne de la Nucleo n'est invente.

## Limites physiques importantes

- OPA810 : modele fournisseur TI existant dans le projet. Comparateurs : coeur TLV3501 adapte utilise comme approximation du TLV3502. LTC6993 : modele existant ADI.
- eFuses, regulateurs, watchdog, references, logique, DAC et relais : approximations fonctionnelles heritees du projet ; certains seuils et delais sont des hypotheses. Les regulateurs herites ne reproduisent pas correctement tous les courants d'entree. Ne PAS utiliser ce fichier pour valider le budget 0,5 A, le courant d'appel ou la thermique.
- ADL5511 : modele comportemental, pas modele fabricant. MCP3208 : capacites d'entree uniquement, conversions et protocole SPI de l'ADC NON modelises. DAC : recepteur SPI fonctionnel simplifie.
- STGAP : retard suppose de 75 ns, seuil UVLO suppose de 12 V ; pas de modele valide de clamp Miller, CMTI ou de perte d'alimentation. DC/DC isoles : transfert idealise avec pertes supposees. TLP291 : CTR et dynamique supposes.
- MOSFET/diodes/PTC/TVS : modeles generiques. Le PTC est une resistance a froid, sans declenchement thermique. Avalanche, SOA, energie admissible, tolerance, ESR et parasites de PCB ne sont pas qualifies.
- Le Tomco reel, le coupleur et le transducteur reel ne font pas partie du schema KiCad : le banc fourni ne les remplace pas par une caracterisation physique. La charge 50 ohms est un stimulus de banc, pas un modele acoustique.

Il s'agit donc d'une **transcription complete de la topologie avec modelisation electrique mixte**, et non d'un jumeau physique valide de chaque circuit integre. La couverture et les omissions ci-dessus sont intentionnellement explicites.

## Regeneration

Depuis la racine du projet : exporter la netlist KiCad actuelle vers `hardware/simulation/ltspice/carte_actuelle/source_netlist.xml`, puis executer `hardware/tools/build_carte_actuelle_ltspice.py`. Le generateur reutilise les regles des anciens modeles sans modifier leurs fichiers.
