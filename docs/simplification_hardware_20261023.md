> Revision active du 29 octobre 2026 : [architecture simplifiee](architecture_simplifiee_20261029.md), 356 composants, 43 circuits integres. Une seule memoire ARMED, rearmement au bouton ; les anciennes commandes Reset/ARM et relectures paralleles ne s appliquent plus. Les sections datees ci-dessous sont historiques.

# Hardware simplifié — état actif du 23 octobre 2026

**État actif après clarification du 23/10/2026 :** limites de durée et budgets de temps ON retirés. Protection instantanée J1/J2 conservée ; moyenne analogique de puissance ~10 s sur J1 seule (U59/U51, seuil U60 sur J16/1). Watchdog et verrouillages conservés. 298 composants. Voir [la description actuelle](puissance_moyenne_10s_20261023.md). Les mentions de temporisateurs/budgets ci-dessous décrivent l’état antérieur.

## Résultat

Schéma : **306 composants contre 332**, soit 26 de moins, dont **13 circuits
intégrés supprimés**. 48 composants retirés et 22 passifs ajoutés aux bornes et
isolations. Les UUID et empreintes des composants conservés restent identiques.
Six pages conservées ; INTERFACE TOMCO remplace seulement l'ancien nom de feuille
WATCHDOG / INTERFACE TOMCO. Les fichiers et identités des feuilles restent.
Aucun firmware ni routage PCB modifié.

Sauvegarde : `tmp/before_simplification_20261023/`, y compris les anciennes notes
dans `docs/`. La présente note remplace les descriptions antérieures de deux DAC,
deux watchdogs et comparateurs de plafond parallèles.

## Fonctions regroupées

- U43 TPS3430 remplace le watchdog U2. U19, superviseur de référence DAC,
  disparaît : celle-ci ne fixe plus ni les plafonds absolus ni le biais RF.
  U18 surveille le 5 V ; U44 le 3,3 V ; U45 la référence fixe HW_REF2V5.
- U14/U16 sont l'unique présence RF, à seuils fixes. U46 assure le maintien
  ~9,98 µs ; U20 et la seconde présence U42 sont retirés.
- U17 utilise ses quatre sorties pour J1 haut/bas et J2 haut/bas. U36 et la
  qualification de son CS par U37 deviennent inutiles.
- Les limites physiques sont inscrites dans les réseaux de seuil ; U39/U41
  et la logique U40 des fenêtres parallèles sont supprimés.
- U47 est l'unique boîtier OU quadruple ; U54 l'unique ET triple à trois voies.
  U52/U55/U57 sont retirés. U25 garde l'armement logiciel, U58 l'acquittement
  physique après défaut : leurs rôles sont différents.
- U56 est remplacé par R124=22 kΩ / C126=1 µF et deux Schmitt U53. R105=10 kΩ
  rappelle le contact ouvert. Constantes de temps nominales : charge 22 ms,
  décharge 32 ms ; qualifier les vrais délais et rebonds, bouton maintenu et
  séquences d'alimentation. [HC14](https://www.ti.com/lit/ds/symlink/sn74hc14.pdf).

## Seuils DAC bornés

U17 : OUT0/OUT1 -> DAC_J1_HI/LO ; OUT2/OUT3 -> DAC_J2_HI/LO. Chaque sortie
arrive au seuil par R15..R18 = 10 kΩ. Chaque seuil haut est aussi relié à
HW_REF2V5 par 1,91 kΩ et à GND par 2 kΩ ; chaque seuil bas par 2,37 kΩ et
1,33 kΩ respectivement. Résistances 0,1 %. Les condensateurs comparateurs
C47/C48 et C91/C92 restent 1 nF. La référence indépendante U38 fournit aussi
le biais 1,25 V via R13/R14, et les seuils fixes de présence 1,27935/1,22065 V.

Avec les relectures en entrées haute impédance, la conversion nominale devient :

`Vseuil = (Vdac/Rdac + Vref/Rref)/(1/Rdac + 1/Rref + 1/Rgnd)`

- Haut : `1,16496 + 0,089003*Vdac` V, soit environ 1,165..1,610 V pour 0..5 V.
- Bas : `0,82810 + 0,078504*Vdac` V, soit environ 0,828..1,221 V pour 0..5 V.

Certaines combinaisons provoquent un dépassement même RF absente, notamment
avec les sorties à zéro : configurer les seuils avant l'acquittement physique.
Une configuration incohérente ne désactive pas les comparateurs. Le futur
firmware devra choisir le gain/référence du DAC, appliquer cette conversion et
vérifier les quatre tensions. Il reste à développer.
[DAC80504](https://www.ti.com/lit/ds/symlink/dac80504.pdf?ts=1747539754545).

Le calcul couvre une enveloppe résistive **±0,5 % en fonctionnement** :
0,1 % initial, exigence de TCR ≤25 ppm/K et allocation de dérive à qualifier.
Il couvre aussi référence 2,4625..2,5375 V, sortie DAC
-0,3..5,8 V ou flottante, GPIO de relecture -0,3..3,6 V derrière 100 kΩ et
injection agrégée ±2 µA. Résultats pour J1 comme J2 :

- Nœud haut ≤1,72475 V ; nœud bas ≥0,77656 V.
- Avec une réserve d'ingénierie de comparaison de 12 mV : haut ≤1,73675 V et
  bas ≥0,76456 V, à l'intérieur des anciens plafonds nominaux 1,747/0,753 V.

L'enveloppe de référence ±1,5 %, la réserve de comparaison et le courant injecté
sont des hypothèses d'ingénierie à qualifier sur le montage et la température.
Elles ne couvrent pas une panne arbitraire de résistance/référence/comparateur.
Les bornes restent indépendantes des consignes logicielles dans ce domaine,
mais partagent désormais les comparateurs programmables : aucune seconde
chaîne RF redondante n'est revendiquée.
[TLV3502](https://www.ti.com/lit/ds/symlink/tlv3502.pdf),
[REF30](https://www.ti.com/lit/gpn/ref30).

## Coupure et acquittement

HEALTH_OK combine 5 V, 3,3 V, référence fixe et watchdog. U54 combine cette
santé, les limites temporelles, les deux budgets, la boucle locale J17 et
OV_OK en HW_CLEAR_N. Sa perte efface U58/HW_PERMIT de manière asynchrone.
Un nouveau front SW2 est accepté uniquement avec Out=0 et absence d'activité RF.
Un bouton maintenu et les fronts ARM du STM32 ne réarment pas ce verrou.

U24/U25 assurent séparément l'armement du tir : HEALTH_OK, CONFIG_OK et
HW_PERMIT sont exigés. CONFIG_OK exige CONFIG_VALID, DAC_CS_N et DAC_LDAC_N.
Un réglage normal désarme donc le tir, sans effacer systématiquement le permis
physique. Un nouveau front ARM reste nécessaire après ce réglage.

U3/U26/U27 commandent GATE ; Q1/U4 commandent SHUTDOWN. La liaison ARMED ->
R33 -> grille Q1 est corrigée : les deux broches R33 étaient précédemment
sur SSR_GATE, sans commande ARMED. Le découplage SSR C14/C15 rejoint maintenant
le 5 V des commandes SSR. PTT Tomco doit rester inactif.

U43 reste câblé SET0=SET1=1, CWD/CRST vers 3,3 V par 10 kΩ, WD rappelé bas
par R3. Cible future : inversion toutes les 2 ms, fronts descendants tous les
4 ms. Fenêtre : borne basse 1,48..2,22 ms, haute 9,35..12,65 ms ; maintien de
défaut 8,5..11,5 ms. Le timeout manquant maximal passe donc de 8,1 ms pour U2
à **12,65 ms**, avant propagation/extinction ampli. Ce compromis est explicite ;
U48 coupe bien plus tôt une activité RF continue. Un logiciel faux qui continue
à fournir le heartbeat reste limité par les gardes RF/temps/budgets.
[TPS3430](https://www.ti.com/lit/ds/symlink/tps3430.pdf).

## Protections et relectures conservées

HW_RF_ACTIVITY = RF_PRESENT OU HW_GATE_ACTUAL, pris sur U31/4 avant R57.
U48 garde ~596,992 µs ; U49 le maintien de train ~9,99424 ms ; U50 la limite de
train ~550,5024 ms. R98/C115 et R101/C116 gardent leurs budgets ON exponentiels
τ=1 s / 4,7 s, seuils ~0,753 / 0,30048 V. ARM ne les efface pas. L'arrêt
d'alimentation finit par effacer leur historique. Ce ne sont pas les futures
intégrations numériques RMS ni une mémoire de dose persistante.

Les GPIO de statut sont isolés par 47 kΩ : WD_OK, ANDOut, Blanking, ARMED,
RF_PRESENT, OV_TRIP, OV2_TRIP. RF_EVENTS utilise 10 kΩ pour limiter le filtrage
des fronts. Ces observations ne commandent pas la protection ; les impulsions
brèves peuvent ne pas apparaître au monitoring. Le retour Blanking reste aussi
inférieur à 0,8 V avec un GPIO à 3,6 V et la carte 3,3 V hors tension, dans le
modèle DC de cette résistance et du rappel R38=10 kΩ.

Les relectures analogiques passent par 100 kΩ / 10 nF. Leur influence est
incluse dans les bornes. Attente initiale proposée avant vérification : 10 ms,
à confirmer au banc avec les broches en entrées sans pull.

- J5/13, /15 : V_OV_HI_MON / V_OV_LO_MON ; /17, /18 deviennent réserves NC.
- J16/1 : réserve NC ; /3, /4 : V_OV2_HI_ADC / V_OV2_LO_ADC ; /5 : OV2_TRIP_MON.
- MCP3208 CH4/CH5 lisent maintenant J2 haut/bas. CH2/CH3 restent J1, CH0/CH1
  RMS et CH6/CH7 rails. Les circuits RMS et le chemin interne ADC sont conservés.

Les autres observations gardent leurs broches physiques et leur polarité.
Le module historique de monitoring et ses noms de colonnes devront être adaptés
lors du développement firmware ; aucun firmware compatible n'est prétendu intégré.

## Vérifications et suite

`tools/verify_simplified_safety.py` vérifie la netlist : 306 composants,
UUID/empreintes, préservation RMS/ADC interne, broches et isolations critiques,
4 108 cas logiques, 1 536 coins résistifs, timers et RC nominaux. Aucun nouveau
défaut ERC ; RF_FRONT/RF_BACK restent les deux anciens labels racine signalés.

Il reste à qualifier tensions/températures/transitoires, références et charge,
rebonds, GPIO forcés, capteurs déconnectés/saturés, latence GATE/SHUTDOWN et
extinction Tomco au banc. Les condensateurs film définitifs et leurs empreintes
restent à confirmer avant fabrication. Le PCB doit être mis à jour. Les seuils
W/J exigent l'étalonnage électrique/acoustique ; J17 reste ouvert par défaut.
Aucune validation d'exposition ou preuve contre toute panne unique n'est fournie.

Le choix initial IRM/TMS et le profil de banc tFUS restent documentés dans les
[notes de recherche](hardware_autonome_tfus.md) ; leurs plafonds médicaux ne
sont pas transférés directement en tensions électriques sur la carte.
