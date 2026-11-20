# Corrections appliquees et reste a valider - 13 novembre 2026

Les corrections logicielles et documentaires sont appliquees. Le schema et le PCB ont ensuite ete corriges : U95/U96 deviennent des XOR 74LVC1G86, R176/R180/R188 passent a 10 kOhm, la numerotation de R186 est alignee et les plans de cuivre sont recalcules. Le bilan actuel est dans `output/hardware_fix_20261113/CORRECTIONS.md` ; le schema actuel de huit pages est `output/hardware_fix_20261113/schema_corrige.pdf`. Le PDF explicatif de 108 pages cite plus bas est une edition anterieure a ces changements materiels.

Quinze cas complets ont ete rejoues avec les courants des drivers reportes sur les alimentations : le nominal reste passant. Trois lacunes sont reproduites : autorisation initiale breve si le serie est deja en panne, perte d'alimentation de derivation invisible tant qu'elle est commandee OFF, absence de retour de la charge fictive. La carte n'est donc pas entierement validee. Les seuils ne sont pas releves.

| Point demande | Travail effectue | Statut reel |
|---|---|---|
| P3 / STOP_N / eFuses | Textes P3/P5/P6 et synthese corriges ; PDF de 108 pages avec pages remplacees et note de correction ; sources HTML corrigees | Corrige |
| Modele complet | Conversion U97 corrigee, macros de demarrage explicites, courants LDO reportes a leur entree, comportement FLT corrige, banc du circuit complet et schema visible | Neuf cas fonctionnels passes ; pas une validation physique |
| Budget de courant | Outil de cumul 5 V/3,3 V/amont, tolerances de limiteurs, marge de conception 20 %, dissipation LDO, fichier de charges a renseigner | INCOMPLETE tant que les maxima documentes/mesures manquent |
| Seuils J1/J2 | Outil d'ajustement independant par voie et gamme, incertitudes et provenance ; rejette jeux incomplets, frequence differente ou mesure non resolue | Pret pour mesures ; profil reel non produit |
| Bruit | Campagne anterieure et contre-exemples conserves ; pas de filtrage arbitraire ajoute susceptible de retarder une protection | Couplages reels et filtrage eventuel a caracteriser |
| HT/transducteur | Resultats HT et risques de reprise conserves ; tenue du transducteur et pulse rating R174 clairement requis | Bloque par caracteristiques et mesures reelles |
| Alimentations isolees | Hypotheses du modele rendues explicites ; aucune valeur typique 15/17 V presentee comme garantie | Demarrage, faible charge et UVLO reels a mesurer |
| Defauts/rearmement | STOP, absence ARM, WD absent, J1/J2 en depassement, perte 12 V, configuration retiree et gamme modifiee testes sur circuit fonctionnel complet | Passes dans le modele ; essai prototype restant |
| Firmware/interfaces | 100 210 assertions C ; trois variantes compilees ; client, integration, ressources et interface KiCad controles | Huit etapes de run_checks passent ; aucune carte flashee |

## Resultat non artificiel des neuf cas complets

La GATE reste basse pendant le demarrage. Dans le cas nominal arme, elle reste continument haute pendant la fenetre 271-281 ms. Les defauts sont injectes a partir d'un etat initialement autorise (sauf absence d'armement/watchdog). Apres defaut, le maintien du bouton ARM ne provoque pas de rearmement automatique.

Verification automatisee : 39 controles dans `output/corrections_20261113/verification.json`. Le circuit complet couvre 414 reperes mais utilise des macros de fonctionnement pour les fonctions analogiques : il ne remplace pas les mesures et les modeles physiques fournisseurs RF/HT. La tenue du bruit global reste non prouvee.

L'audit KiCad ne cache pas les avertissements : il reconnait uniquement les trois `ground_pin_not_ground` sur GNDISO de U86/U89/U99, et verifie explicitement que ces broches rejoignent SER_SRC/SHT_SRC/DUM_SRC et le retour isole du convertisseur correspondant. Toute autre violation fait echouer le controle. Il ne faut pas relier ces sources flottantes a GND pour supprimer les avertissements.

## Fichiers a utiliser

- Schema complet executable : `simulation/ltspice/carte_fonctionnelle/system_checked.asc`.
- Documentation corrigee : `docs/documentation_carte/Documentation_carte_RF_Safety_corrigee.pdf` ; l'original Downloads reste intact.
- Budget : `output/corrections_20261113/power_loads_to_measure.json` et `power_budget.json`. Les courants non renseignes restent inconnus et ne peuvent pas donner PASS.
- Mesures d'etalonnage : `output/corrections_20261113/calibration_measurements.csv`.
- Ajustement de calibration : `firmware/stm32f401/tools/fit_electrical_calibration.py`. Les tensions fast sont les amplitudes crete par rapport au biais, mesurees a l'entree des comparateurs ; fournir une borne positive d'erreur de seuil en volts.
- Firmware : `firmware/stm32f401/build/check_results.json` et `output/corrections_20261113/firmware_checks.log`.
- Campagne anterieure : `simulation/ltspice/stress_20261113/RAPPORT.md`.

Le profil candidat issu de mesures electriques reste `qualified=false` et toutes ses qualifications restent fausses. Aucun coefficient acoustique d'exemple n'est transforme en mesure. Les profils existants et les seuils de production ne sont pas augmentes.

## Ce qui exige encore le prototype ou les donnees du fabricant

1. Consommations maximales/inrush avec Nucleo et RECOM, selon les cavaliers E5V/USB retenus ; temperature des LDO et des MOSFET.
2. Mesures de gains et erreurs sur J1/J2, deux gammes et frequence de travail ; mesure des seuils DAC et relecture ADC ; reponse aux tirs courts.
3. Tension admissible et impedance du transducteur reel ; limites impulsionnelles du composant effectivement monte en R174 ; specification de la charge fictive.
4. Delais GATE-RF, VGS/VDS et retours d'etat des trois interrupteurs lors de perte d'alimentation, court-circuit de MOSFET et reprise.
5. Bruit effectivement couple sur RF_CMP/references/rails, puis etude de filtrage avec re-etablissement des bornes de detection.
6. Watchdog et acquisition sous charge reelle, E-stop, gel MCU/PC et branchements USB/12 V dans les configurations prevues.

Sans ces donnees, choisir un nouveau convertisseur, un seuil plus haut, un filtre definitif ou un autre MOSFET ne serait pas une correction justifiee. Les choix restent explicitement ouverts.

Sources constructeur consultees : TI TPS2596 (FLT, equation Ilim), TI OPA810/TLV3502/TPS7A26, ADI ADL5511, ST STGAP2S, RECOM RxxP2xx. Certaines valeurs de modele sont encore des hypotheses ; voir les fichiers de couverture.
