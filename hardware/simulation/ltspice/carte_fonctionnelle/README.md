# Circuit complet - mode fonctionnel

Ouvrir **system_checked.asc** pour voir les 414 reperes et executer les neuf scenarios. Les symboles `.asy`, `parts.lib`, `scenario_system.inc` et `models/` doivent rester dans ce dossier. `system_checked.net` est le banc equivalent utilise pour les mesures, et `system_checked.plt` configure les courbes.

Les neuf cas s'executent de 0 a 320 ms. L'armement manuel est maintenu pour verifier qu'un retour a la normale apres defaut ne rearme pas automatiquement. Le scenario nominal doit presenter une GATE continue pendant la fenetre de verification : une GATE toujours basse ne peut pas faire passer les tests.

## Modele et limites

Les connexions et composants viennent de la netlist KiCad actuelle. Les macros analogiques de ce dossier sont **fonctionnelles** : elles permettent de tester le demarrage et l'interverrouillage sans utiliser les modeles RF fournisseurs hors de leur domaine d'alimentation. Elles ne prouvent pas le bruit, la stabilite, la thermique ou les retards physiques.

Corrections : entree auxiliaire du AND U97 fixee a VDD, courants de LDO reportes a leur entree, activation progressive du LDO et plancher UVLO fonctionnel, FLT eFuse non active pour une simple UV/limitation, consommation ADL dependant du rail, OPA et comparateurs fonctionnels au demarrage. Le monostable a un maintien suppose de 1 ms. Les pilotes et convertisseurs isoles restent approximatifs ; leur UVLO, leur courant d'appel et la tension de grille reelle restent a mesurer.

Les charges ajoutees 150 ohms sur 5 V et 3,3 V sont des charges de test, PAS le budget certifie de la carte. Le firmware n'est pas execute par LTspice ; les sorties MCU sont des stimuli SPI/GPIO. Les conversions ADC et la calibration acoustique ne sont pas modelisees.

Resultats et assertions : `output/corrections_20261113/verification.json` a la racine du projet. Les simulations RF fournisseurs et HT anterieures restent dans `hardware/simulation/ltspice/stress_20261113` avec leurs limites propres.

Regeneration : `hardware/tools/build_carte_actuelle_ltspice.py --functional`, puis `hardware/tools/build_system_20261113.py`. Verification : `hardware/tools/verify_corrections_20261113.py` apres execution LTspice.
