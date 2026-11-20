> Revision active du 29 octobre 2026 : [architecture simplifiee](architecture_simplifiee_20261029.md), 356 composants, 43 circuits integres. Une seule memoire ARMED, rearmement au bouton ; les anciennes commandes Reset/ARM et relectures paralleles ne s appliquent plus. Les sections datees ci-dessous sont historiques.

> Historique : les corrections du 26 octobre sont appliquees. Voir [la revision actuelle et ses limites](corrections_schemas_20261026.md) ; les valeurs et circuits de ce document de revue ne decrivent pas tous le schema courant.

# Protections matérielles actives — puissance instantanée et moyenne J1

> **Revue ultérieure du 23/10 : cette description ne vaut pas validation.** Voir [audit matériel](audit_medical_20261023.md) et ses calculs indépendants. La moyenne reste non qualifiée pour tous les profils pulsés ; le seuil nominal MCP4921 en gain 1 atteint 102,82 mV, les 132,8 mV ci-dessous correspondent à une hypothèse de saturation. Le budget comparateur et les marges de supervision restent à corriger. Le coupleur est confirmé non choisi. R56/R57 sont désormais 10 kΩ, C32/C33/C34 ont une empreinte 0603, et les deux étiquettes orphelines ont été supprimées. Les résultats ERC anciens ci-dessous concernent l'état antérieur ; le nouvel ERC ne signale aucune violation selon les règles configurées.

État du 23 octobre 2026, après clarification de l’utilisateur. Schéma seulement : aucun firmware ni routage PCB modifié. Six feuilles conservées, 298 composants contre 306 précédemment. Sauvegarde : `tmp/before_power_average_20261023/`.

## Ce qui déclenche une coupure indépendante

- Dépassement instantané sur J1 **ou** J2 : fenêtres rapides existantes U13/U33, seuils du DAC U17 bornés par les réseaux résistifs alimentés par HW_REF2V5. Aucun changement des fenêtres RF.
- Dépassement de la puissance incidente J1 lissée analogiquement autour de 10 s : nouvelle chaîne U59/U51A. Aucune moyenne de puissance J2 demandée.
- Entrée du nouveau convertisseur hors plage : U51B déclenche la même coupure que les comparateurs rapides.
- Défaut watchdog U43, sous-tension 5 V/3,3 V/référence fixe, STOP ou boucle physique HW_CAL_OK ouverte : protections conservées.

Un défaut efface HW_PERMIT (U58), puis ARMED (U25), inhibe GATE et relâche la commande SHUTDOWN. Le retour à une mesure normale ne réarme pas automatiquement. Acquittement physique au repos, puis armement logiciel nécessaires. Le watchdog détecte une activité WDI incorrecte ; il ne détecte pas toute erreur logicielle qui laisserait WDI valide.

## Limites de durée retirées

U48/U49/U50 et leurs composants associés sont retirés : plus de limite matérielle d’impulsion ~597 µs ni de train ~550 ms. Les anciens budgets de temps ON R98/C115 et R101/C116 disparaissent également. Les durées de tir, trains, pauses et fenêtres numériques seront gérées par le STM32.

U46 reste pour maintenir la détection de présence RF environ 10 µs et empêcher un acquittement pendant une activité. L’antirebond du bouton, le délai de supervision d’alimentation et le watchdog sont conservés : ils ne limitent pas la durée des tirs.

## Mesure analogique de puissance moyenne

Prélèvement sur **VRMS de U8 broche 11**, avant R1, nommé VRMS_J1_RAW. R128=100 kΩ et R129=22,1 kΩ atténuent cette tension d’environ 0,181, en tenant compte des ~100 Ω de sortie du détecteur. U59 LTC1966, alimenté en 3,3 V et activé en permanence par sa broche ENABLE à la masse, effectue une seconde opération RMS. C128=100 µF film assure le lissage lent. Pas de commande d’effacement logiciel de C128.

En première approximation, si la sortie du détecteur rapide est proportionnelle à la racine de la puissance :

`V59 ≈ a × sqrt(moyenne_lissée(VRMS_J1²))`

Comparer V59 à un seuil de tension est donc équivalent à comparer une puissance moyenne à un seuil. Lisser directement VRMS avec un RC aurait moyenné l’amplitude et sous-estimé la puissance des impulsions. L’offset et le gain réels du détecteur nécessitent une calibration ; cette relation ne constitue pas une conversion universelle en watts.

L’estimation de premier ordre utilise l’impédance de sortie fermée typique de 85 kΩ du LTC1966 : constante de temps dans le domaine de la puissance ≈85 kΩ ×100 µF = **8,5 s**. La tension de sortie ne suit pas une réponse RC linéaire pour de grands changements. Cette valeur est nominale, sans garantie de tolérance d’impédance interne : vérifier le temps de réponse réel sur banc. La mémoire est exponentielle, et conserve une contribution des signaux antérieurs à 10 s. À puissance constante sous le seuil, aucun arrêt n’est imposé par la seule durée.

C128 : famille candidate WIMA MKS4C061007F, 100 µF/63 V, tolérance 10 %, boîtier 41,5×19×32 mm, pas 37,5 mm. L’empreinte correspond à ces dimensions ; suffixe de commande à finaliser avec tolérance/conditionnement. Isolation minimale à 20 °C de la série : RC≥3000 s, soit ≥30 MΩ à 100 µF. Qualifier fuite, absorption diélectrique et température. Ce condensateur est volumineux : environ 42×19 mm. Nettoyer et garder la zone CAVE à haute impédance ; aucun GPIO ni ADC n’est directement relié à cette sortie.

## Réglage et plafond matériel

U60 MCP4921-ESN ajoute un seuil réglable de moyenne, en partageant SPI2 avec les circuits existants. CS distinct **DAC_AVG_CS_N sur J16/1 (PB2)**, rappelé haut par R132=10 kΩ ; LDAC câblé à GND. Alimentation 3,3 V, référence HW_REF2V5. Le futur firmware devra gérer ce DAC et son format de mot ; aucun firmware écrit ici.

R133=100 kΩ depuis le DAC, R134=1 MΩ depuis HW_REF2V5, R135=3,9 kΩ vers GND bornent AVG_J1_LIMIT :

`Vlim ≈ 0,00935 + 0,03740 × Vdac`

Pour Vdac=0…3,3 V : environ 9,35…132,8 mV. En arrêt ou sortie DAC flottante, le seuil revient près de 9,7 mV ; il ne monte pas au plafond. L’enveloppe étudiée (résistances ±0,5 % effectifs, référence ±1,5 %, sortie DAC −0,3…3,6 V ou flottante) donne un maximum ~145,5 mV avant offset comparateur. Avec 12 mV de marge indicative, le seuil équivaut à ~0,871 V RMS sur VRMS_J1_RAW, **avant** erreurs du détecteur, du convertisseur, du condensateur et du couplage RF. Ces valeurs ne sont pas des limites cliniques ni des watts acoustiques. La calibration du coupleur et du transducteur doit définir le plafond physique approprié et peut imposer d’autres résistances.

U51A MCP6562 est réutilisé : entrée+ sur Vlim, entrée− sur V59, sortie HW_AVG_OK. U51B compare AVG_J1_IN à un seuil fixe ~0,794 V (R130=21,5 kΩ/R131=10 kΩ) et force un défaut avant la limite différentielle de 1 V du LTC1966. Réutilisation de U47 pour combiner ce défaut aux défauts rapides, de U54 pour autoriser le fonctionnement et qualifier les deux CS DAC. Aucun nouveau boîtier logique.

## Isolement du STM32

J5/2 et J5/4 passent sur **Analog1_MCU / Analog2_MCU**, prélevés sur les buffers U29A/B existants à travers R136/R137=1 kΩ. Les entrées brutes Analog1/Analog2 et VRMS_J1_RAW n’ont plus de GPIO relié directement. La configuration accidentelle de ces GPIO en sortie charge le côté buffer ; elle ne commande pas directement le détecteur ou C128. Vérifier aussi les transitoires et séquences d’alimentation sur banc. Les chemins internes RMS et MCP3208 et les isolations des seuils rapides sont conservés.

## Vérifications et reste à qualifier

`tools/verify_power_average.py` contrôle la netlist exportée, les UUID/empreintes conservés, les connexions internes RMS/ADC et RF rapide, les plafonds passifs, l’isolement et 1034 cas de logique/verrouillage. Il énumère 1536 coins pour les seuils RF et 48 pour le nouveau seuil de moyenne. Un modèle analytique vérifie qu’une puissance faible continue reste autorisée et qu’un doublement d’amplitude multiplie par quatre le terme moyenné. Ce n’est pas une simulation analogique du composant.

ERC : aucune nouvelle violation ; deux erreurs d’étiquettes RF_FRONT/RF_BACK préexistantes restent sur la racine. Les schémas sont relus visuellement. Le routage PCB n’est pas mis à jour.

Avant validation matérielle : choix final de C128, calibration RF/puissance, offset du MCP6562 (jusqu’à ~10 mV selon conditions), gain/offset ADL5511, bande passante et facteur de crête des impulsions, fuite CAVE/PCB à chaud, constante de temps et démarrage, défaut watchdog, acquittement maintenu, comportement pendant écriture DAC, et délai réel d’extinction TOMCO. Une panne matérielle du détecteur ou un condensateur en court-circuit n’est pas couverte par cette architecture simple. L’indépendance du calcul STM32 n’équivaut pas à une garantie de tolérance à toute panne.

## Sources fabricants

- [LTC1966, fonction RMS, broches, CAVE, réponse temporelle et charge de sortie](https://www.analog.com/media/en/technical-documentation/data-sheets/1966fb.pdf), sections Applications Information / Troubleshooting.
- [ADL5511, sortie VRMS référencée à la masse, gain et offset](https://www.analog.com/media/en/technical-documentation/data-sheets/adl5511.pdf).
- [MCP4921, SPI, LDAC, arrêt et sortie à haute impédance](https://ww1.microchip.com/downloads/en/DeviceDoc/22248a.pdf).
- [WIMA MKS4, dimensions 100 µF et isolation](https://www.wima.de/wp-content/uploads/media/e_WIMA_MKS_4.pdf), pages 1–2.
