import fs from 'node:fs/promises';
import path from 'node:path';
import { createRequire } from 'node:module';
import { pathToFileURL, fileURLToPath } from 'node:url';
const bundledRequire = createRequire('~/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/runtime.cjs');
const { Workbook } = await import(pathToFileURL(bundledRequire.resolve('@oai/artifact-tool')).href);
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const target=path.join(root,'todo - Feuille 1.csv');
const original=await fs.readFile(target,'utf8');
const wb=await Workbook.fromCSV(original.replace(/^\uFEFF/,''),{sheetName:'TODO'});
const sheet=wb.worksheets.getItem('TODO');
const prior=sheet.getUsedRange().values;
const header=prior[0];
if(header.length!==4 || header[0]!=='Bloc fonctionnel') throw Error('Unexpected CSV template');
const inventoryStart=prior.findIndex(r=>r[0]==='Matériel déjà présent :');
if(inventoryStart<0) throw Error('Original inventory footer missing');
const inventory=prior.slice(inventoryStart).map(r=>Array.from({length:4},(_,i)=>r[i]??''));
const blocks=[];
function add(group,component,reference,...requirements){blocks.push({group,component,reference,requirements});}
const TBD='À sélectionner / dimensionner';
const gan='Renesas TP65B110HRU — candidat non qualifié RF';
const driver='TI UCC21520 ou équivalent compatible — candidat';
const source='Sources : docs/schemas/pipeline-securite.html (pages 1–8) ; docs/suivi_projet.md ; brief initial conservé dans docs/brief_initial_original.txt.';

add('Architecture générale','Design basis / worst-case RF', 'Base de travail à confirmer',
 'Bande RF : 200 kHz à 2 MHz ; ligne nominale 50 ohms ; priorité patient puis amplificateur.',
 'Puissance maximale provisoire de dimensionnement : 120 W CW. Confirmer la borne réelle et ses tolérances avant choix définitif.',
 'Cas de défaut : réflexion complète, toute phase, circuit ouvert ou court-circuit ; supposer que l’ampli continue à émettre.',
 'À 120 W sur 50 ohms : 77,46 V RMS / 109,54 V crête incidents ; 1,55 A RMS / 2,19 A crête incidents.',
 'Sous réflexion complète : maxima locaux théoriques 219,09 V crête ou 4,38 A crête selon phase ; ajouter surtensions et marges. Les contraintes du LC/piezo sont à calculer séparément.',
 'Correction de l’ancien CSV : 100 W sur 50 ohms = 70,71 V RMS et 100 V crête.',
 'Aucun atténuateur permanent de forte puissance dans la voie utile. Les atténuateurs de mesure restent nécessaires.',source);
add('Architecture générale','Safety1 / Safety2 interfaces', 'Schémas anglais pages 1–8',
 'Safety1 : entrée GENERATOR RF ; sortie AMPLIFIER RF IN ; entrée RF_ENABLE depuis Safety2 ; entrée DC POWER.',
 'Safety2 : entrée RF IN depuis l’ampli ; sortie RF OUT vers LC/câble/transducteur ; entrées E-stop, reset, alimentation et supervision isolée.',
 'Safety2 contient les mesures, détecteurs de défaut, latches, contrôleur de transfert, drivers et switches de puissance. Sortie RF_ENABLE vers Safety1 ; INHIBIT ampli complémentaire.',
 'Un même nom de signal désigne la même connexion entre pages. RF RETURN désigne le retour coaxial ; ne pas le confondre avec la terre de protection.',
 'Les sources et références listées sont des pistes de sélection, pas une nomenclature approuvée. Les valeurs non fixées restent explicitement à dimensionner.');
add('Chaîne RF externe','Waveform generator','À acquérir — référence à sélectionner',
 'Générer 200 kHz–2 MHz avec amplitude, nombre de cycles, durée de burst, PRF et duty cycle réglables.',
 'Niveau de sortie compatible avec l’entrée de l’ampli et la tenue du switch Safety1 ; documenter l’amplitude maximale, l’impédance et les transitoires.',
 'La panne en émission continue est un cas à traiter par Safety1 et Safety2. Une commande logicielle STOP seule ne constitue pas la coupure matérielle.');
add('Chaîne RF externe','RF power amplifier','Tomco BT00100-AlphaS-CW — matériel présent',
 'Caractériser l’interface RF 50 ohms et l’entrée externe GATE/INHIBIT ; 120 W max est la base provisoire retenue.',
 'Aucune protection interne Tomco créditée pour démontrer l’isolement patient ou la protection contre le retour.',
 'La première réflexion peut atteindre l’ampli avant la bascule ; déterminer sa tenue transitoire sans supposer le succès de son inhibit.',
 'Source de la limite approximative et des interfaces : https://www.tomco.com.au/assets/standard_cw/DS006697C.pdf');

add('Safety1 — RF','Absorptive RF switch',TBD,
 '1 voie RF : GENERATOR RF → RF IN → RF OUT → entrée ampli ; bande 200 kHz–2 MHz et impédance 50 ohms.',
 'RF_ENABLE = 1 autorise la transmission ; 0 bloque. État bloqué requis à la mise sous tension, commande flottante, sous-tension et perte d’alimentation.',
 'En blocage : terminaison absorptive côté générateur ; vérifier son comportement réel hors tension et la puissance maximale AWG absorbable.',
 'Qualifier pertes ON, distorsion et isolation OFF sur toute la bande ; fixer l’isolation minimale à partir du gain ampli et du niveau RF résiduel admissible.',
 'Temps de coupure et niveau résiduel à mesurer au niveau de l’ampli ; aucune référence de switch ni délai total garanti retenus.');
add('Safety1 — RF','50-ohm termination','Intégrée au switch absorptif ou réseau externe',
 'Terminer le côté générateur lorsque la transmission est bloquée ; support de toute la puissance AWG et de ses transitoires.',
 'Résistance et montage adaptés à 200 kHz–2 MHz ; vérifier échauffement et impédance en état alimenté et hors tension.');
add('Safety1 — commande','AND gate / enable logic','Logique rapide avec état bas imposé',
 '2 entrées distinctes : RF_ENABLE de Safety2 et SUPPLY_OK local ; sortie vers le buffer du switch.',
 'Transmission autorisée uniquement si les deux entrées sont valides ; résistances de rappel vers inhibition sur fils ouverts et pendant le démarrage.',
 'Niveaux logiques, alimentation, hystérésis éventuelle et délai maximal à vérifier avec le driver.');
add('Safety1 — commande','Logic buffer / driver','Buffer adapté au switch RF retenu',
 'Entrée depuis la porte AND ; sortie sur la broche ENABLE du switch RF.',
 'Adapter niveaux, polarité, courant et front à la charge de commande ; empêcher les impulsions d’activation au démarrage ou à l’arrêt.',
 'Arrêt matériel prioritaire sur l’autorisation logicielle ; délai inclus dans le budget de coupure.');
add('Safety1 — alimentation','Supply monitor','Superviseur de sous-tension à sélectionner',
 'Entrée sur le rail local ; sortie SUPPLY_OK vers la porte AND.',
 'Détecter sous-tension, démarrage et disparition du rail ; seuil/hystérésis choisis avant la zone de fonctionnement indéfinie du switch et du driver.',
 'Le rail DC alimente aussi la logique et le switch ; vérifier la séquence de montée/descente complète.');

add('Safety2 — captation RF','Dual directional coupler',TBD,
 '1 ligne principale RF IN / RF OUT et 2 ports de mesure séparés : FORWARD_RF et REVERSE_RF.',
 'Bande 200 kHz–2 MHz ; cible initiale de tenue >= 150 W CW, à vérifier au pire échauffement et sous réflexion complète.',
 'Cibles initiales : couplage -30 à -40 dB ; directivité >= 25 dB ; pertes d’insertion < 0,2 dB, sur toute la bande.',
 'Étalonner forward/reverse, directivité, déséquilibre et dérive ; ces erreurs doivent entrer dans le seuil de réflexion.',
 'Vérifier explicitement ouvert/court-circuit et les tensions/courants max ; une fiche à charge adaptée ne suffit pas.',
 'Les pistes Werlatone/Mini-Circuits/tore FT50-43 de l’ancien tableau ne sont pas des choix qualifiés ; aucune référence confirmée.');
for (const [ch,net,out] of [[1,'FORWARD_RF','FORWARD_LEVEL'],[2,'REVERSE_RF','REVERSE_LEVEL']]) {
 add(`Safety2 — mesure CH${ch}`,'Fixed RF attenuator',TBD,
  `1 atténuateur dédié à ${net} ; placé entre le port couplé et son détecteur RF.`,
  'Impédance 50 ohms ; bande 200 kHz–2 MHz ; atténuation calculée avec le couplage et la plage admissible du détecteur, saturation et transitoires inclus.',
  'À 120 W incidents : un couplage idéal -30 dB donne 0,12 W ; -40 dB donne 0,012 W. Ajouter marge, directivité et désadaptation dans le bilan réel.',
  'Tolérance cible initiale +/- 0,2 dB ; puissance à dimensionner. Les anciennes valeurs 2–5 W et -10 dB ne sont pas automatiquement nécessaires.',
  'Ne pas insérer cet atténuateur dans le chemin principal de puissance.');
 add(`Safety2 — mesure CH${ch}`,'RF power detector',TBD,
  `Entrée : ${net} atténué. Sortie : ${out}, tension de mesure représentant la puissance ${ch===1?'incidente':'réfléchie'}.`,
  'Bande réelle incluant 200 kHz–2 MHz ; plage dynamique compatible avec les seuils et les bursts les plus courts.',
  'Forward et reverse doivent être sur une échelle de puissance commune avant comparaison ; ne pas appliquer le ratio de puissance directement à deux sorties logarithmiques ou d’amplitude.',
  'Déterminer temps d’établissement, réponse au premier burst, récupération de saturation, bruit et dérive en température.',
  'Si un boîtier double est choisi : 2 canaux physiques distincts, un par port ; documenter les défaillances communes du boîtier.');
}
for(const [ch,node,net] of [[3,'A, avant PS1/PS2','AMPLIFIER_V_SAMPLE'],[4,'B, après PS1/PS2','OUTPUT_V_SAMPLE']]){
 add(`Safety2 — mesure CH${ch}`,'RF voltage divider','Diviseur résistif/capacitif compensé HF',
  `Entrée : nœud ${node}. Sortie séparée : ${net}.`,
  'Bande 200 kHz–2 MHz ; charge sur la ligne suffisamment faible ; cible initiale impédance > 5 kohms à vérifier avec les capacités parasites.',
  'Tenue calculée sur 219,09 V crête théoriques côté ligne plus surtensions et marge. L’ancienne valeur 250 V crête ne constitue pas une validation.',
  'Répartir tensions, dissipation et distances entre composants ; caractériser rapport, phase, erreur et saturation.');
 add(`Safety2 — mesure CH${ch}`,'Input protection + buffer',TBD,
  `Entrée ${net} ; sortie vers le détecteur dédié de CH${ch}.`,
  'Limiter le niveau sur le détecteur sans charger excessivement la ligne ; vérifier capacité des diodes, bande passante et récupération après surcharge.',
  'Prévoir état diagnostiquable en perte de rail, rupture du capteur ou saturation ; éviter qu’un signal nul erroné soit interprété comme absence de danger.');
}
add('Safety2 — mesure CH3','Peak detector',TBD,
 'Entrée : AMPLIFIER_V_SAMPLE après protection/buffer ; sortie : PEAK_LEVEL vers le comparateur de tension.',
 'Capturer les crêtes pertinentes d’une RF bipolaire et des bursts ; spécifier droop, temps d’acquisition et erreur sur toute la bande.',
 'Un objectif rapide ne garantit pas la capture du premier cycle : mesurer le délai à 200 kHz (période 5 microsecondes) et 2 MHz.',
 'Une tension mesurée avant le LC ne borne pas à elle seule la tension du piezo ; valider le transfert ou ajouter une mesure au transducteur.');
add('Safety2 — mesure CH4','Envelope detector',TBD,
 'Entrée : OUTPUT_V_SAMPLE après protection/buffer ; sortie : OUTPUT_RF_LEVEL.',
 'Détecter les fuites RF après ouverture des switches ; sensibilité, bruit et temps de décroissance compatibles avec le seuil résiduel défini.',
 'Étalonner le niveau résiduel pendant l’arrêt et les tests avant armement ; vérifier la capacité du capteur à révéler un switch en court-circuit.');

for(const [id,stop] of [['PS1','STOP_1'],['PS2','STOP_2']]){
 add('Safety2 — voie RF principale',`Bidirectional power switch ${id}`,gan,
  `${id} est l’un des 2 interrupteurs RF en série. Conduit en émission autorisée ; bloque sur défaut.`,
  `Commande ${id}_ON ; inhibition matérielle prioritaire ${stop} appliquée aux deux canaux du driver.`,
  'Conduction et blocage des deux polarités ; tenue 200 kHz–2 MHz / 120 W CW provisoires, réflexion complète toutes phases et transitoires de bascule.',
  '2 commandes de grille référencées à leurs sources respectives pour l’approche double grille ; normalement bloqué hors alimentation.',
  'Qualifier pertes ON, température, distorsion et fuite OFF liée aux capacités ; résistance DC et tenue 650 V du candidat ne qualifient pas sa fonction RF.',
  'Démontrer la coupure restante si l’autre switch est en court-circuit ; traiter aussi détection, drivers, alimentation et défaillances communes.',
  'Source candidat : https://www.renesas.com/en/document/dst/tp65b110hru-datasheet');
}
for(const [id,load] of [['DA','A'],['DB','B']]){
 add('Safety2 — décharge',`Bidirectional load switch ${id}`,gan,
  `Commande ${id}_ON ; 2 canaux de grille séparés. Connecte le nœud ${load} à la charge ${load}.`,
  'Normal : bloqué. Défaut : conduction commandée selon la séquence de transfert validée.',
  'Dimensionner conduction, blocage, courant impulsionnel, énergie et température selon la charge et toute phase RF.',
  'Un switch normalement bloqué ne connecte pas spontanément sa charge hors tension ; prévoir maintien d’énergie ou repli approprié.',
  'Source candidat : https://www.renesas.com/en/document/dst/tp65b110hru-datasheet');
}
add('Safety2 — décharge','Resistor load A / heatsink','Charge RF 50 ohms à sélectionner',
 'Entrée par DA depuis le nœud A ; retour coaxial RF. Absorber toute la puissance encore produite par l’ampli.',
 'Puissance admissible continue au pire environnement >= maximum ampli confirmé avec marge ; 120 W est la base provisoire, pas une puissance nominale de charge suffisante sans marge.',
 'Vérifier adaptation 50 ohms de 200 kHz à 2 MHz, refroidissement, température ambiante, connecteurs et modes de panne.',
 'Sonde thermique sur la charge/dissipateur ; interdire l’armement si charge absente, défectueuse ou trop chaude, selon diagnostic à concevoir.');
add('Safety2 — décharge','Damping resistor load B',TBD,
 'Connexion proposée : nœud B → DB → résistance → retour RF ; position à confirmer avec LC/câble/piezo.',
 'Calculer impédance et énergie à absorber à partir du réseau résonant réel ; ne pas imposer 50 ohms directement au piezo.',
 'Vérifier contraintes crête, énergie impulsionnelle, répétition des défauts et retour possible de l’énergie du transducteur.',
 'Mesurer l’amortissement électrique et le ring-down acoustique ; une charge B ne garantit pas une extinction acoustique instantanée.');
add('Safety2 — transitoires','Voltage clamps / RC snubbers',TBD,
 'Ajouter aux emplacements déterminés par le modèle des switches, pistes, câble, LC et transducteur.',
 'Borner les surtensions et absorber l’énergie d’interruption dans les limites des composants ; inclure ouvert/court-circuit et ampli toujours actif.',
 'Choisir seuil d’écrêtage, capacité parasite, résistance, énergie et répétition ; ne pas compter sur une avalanche non spécifiée.',
 'Vérifier que les protections ne dégradent pas l’isolation OFF, la forme d’onde et l’adaptation ON.');
for(const id of ['PS1','PS2','DA','DB']){
 add('Safety2 — commande de puissance',`Isolated gate driver ${id} — CH1 + CH2`,driver,
  `2 canaux par switch ${id} : CH1 vers gate 1/source 1 ; CH2 vers gate 2/source 2. Total de l’architecture : 8 canaux pour 4 switches.`,
  `Les deux entrées COMMAND reçoivent ${id}_ON ; ${id.startsWith('PS')?'les deux entrées DISABLE reçoivent '+(id==='PS1'?'STOP_1':'STOP_2')+' avec priorité sur COMMAND.':'surveillance DRIVER_SUPPLY_OK et gestion dédiée de la perte d’alimentation.'}`,
  'Alimentation et retour flottants adaptés à chaque source ; isolation, CMTI et capacités parasites compatibles avec la RF bipolaire.',
  'Tension de grille, courant de charge/décharge, résistances et UVLO à sélectionner pour le transistor exact. Le candidat Renesas recommande 9 V ; vérifier toute la plage du driver et les surtensions.',
  'Délai maximal, dispersion CH1/CH2 et état au démarrage/arrêt à qualifier. Les 33 ns typiques du candidat TI ne sont pas une garantie de coupure du système.',
  'Source candidat : https://www.ti.com/lit/ds/symlink/ucc21520.pdf');
}
add('Safety2 — commande de puissance','Gate resistors / clamps / pull-downs',TBD,
 'Un réseau adapté par grille : 8 grilles au total dans l’architecture double grille.',
 'Limiter oscillations, dv/dt induit et dépassements de tension ; imposer l’état bloqué sans commande.',
 'Routage court gate/source avec retour dédié ; dimensionnement par modèle et essais, pas par reprise directe du circuit d’essai fabricant.');

add('Safety2 — détection','Reflection ratio comparators + scaling',TBD,
 'Entrées : REVERSE_LEVEL et FORWARD_LEVEL sur échelle de puissance compatible ; sortie logique REFLECTION_FAULT.',
 'Défaut si P_rev >= alpha × P_fwd ; alpha défini par la désadaptation acceptable et les erreurs de mesure, pas fixé arbitrairement.',
 'Prévoir un comparateur de limite absolue de puissance inverse et une règle lorsque P_fwd est trop faible pour un ratio fiable.',
 'Si plusieurs sorties de comparateurs sont utilisées : combiner par logique adaptée ; ne pas relier directement des sorties push-pull.',
 'Inclure hystérésis, bruit et éventuel filtrage dans le délai réel de déclenchement ; caractériser démarrage de burst et saturation.');
add('Safety2 — détection','Peak voltage comparator','Comparateur rapide à sélectionner',
 '2 entrées : PEAK_LEVEL mesuré et PEAK_LIMIT ; sortie VOLTAGE_FAULT.',
 'Déclencher au dépassement ; plage de mode commun, offset, hystérésis et polarité compatibles avec les détecteurs et le DAC.',
 'Objectif initial de propagation < 20 ns à évaluer au survoltage réel minimal et sur température ; inclure les délais du détecteur.');
add('Safety2 — détection','Average-power circuit + comparator','Intégrateur/filtre + comparateur ou équivalent à qualifier',
 'Entrée FORWARD_LEVEL ; moyenne comparée à AVG_POWER_LIMIT ; sortie POWER_FAULT.',
 'Définir fenêtre et méthode de moyenne avec le protocole ; 100 ms–1 s de l’ancien tableau reste une piste, pas une règle universelle.',
 'La puissance incidente moyenne fournit un plafond conservateur ; elle ne mesure pas directement la puissance acoustique délivrée au patient.',
 'Qualifier bursts, duty cycle, saturation, initialisation et dépassement ; empêcher la remise à zéro qui effacerait une exposition encore pertinente.');
add('Safety2 — détection','RF-presence comparator',TBD,
 'Entrées : FORWARD_LEVEL et RF_ON_THRESHOLD ; sortie RF_PRESENT commune aux entrées des deux contrôleurs temporels.',
 'Observer la RF réellement produite après l’ampli ; ne pas se baser uniquement sur le trigger AWG.',
 'Seuil au-dessus du bruit mais assez bas pour révéler l’émission dangereuse minimale ; hystérésis et temps de relâchement à dimensionner.',
 'Ne pas créer de faux intervalles OFF entre cycles RF ou pendant les creux de l’enveloppe.');
add('Safety2 — temporisation','Hardware burst timer / anti-CW','Compteur ou temporisateur matériel avec plafond non contournable',
 'Entrées : RF_PRESENT et BURST_TIME_LIMIT ; sortie BURST_FAULT.',
 'Déclencher si la durée continue RF dépasse le plafond du protocole ; aucun seuil universel 500 ms retenu.',
 'Un nouveau front/trigger ne doit pas repousser indéfiniment la limite. Un monostable réarmable 74HC123 seul n’est pas une preuve d’anti-CW.',
 'Définir durée OFF minimale de réinitialisation, résolution, tolérances d’horloge, démarrage et réponse à CW.');
add('Safety2 — temporisation','Sliding-duty-cycle counter / accumulator','Logique dédiée ou FPGA/MCU surveillé indépendamment',
 'Entrées : RF_PRESENT, DUTY_LIMIT et durée de fenêtre ; sortie DUTY_FAULT.',
 'Calculer la fraction de temps RF_ON sur une fenêtre glissante, pas uniquement des fenêtres consécutives fixes.',
 'Consigne déterminée par le protocole thermique validé ; aucun plafond universel de 10–30 % retenu.',
 'La fenêtre <= 30 s citée par ITRUSST concerne le moyennage de puissance acoustique dans son cadre ; ne pas en déduire seule un duty maximal.',
 'Conserver l’historique nécessaire aux frontières de fenêtre et après arrêt/reprise ; définir résolution, erreur maximale et tests de rafales en bord de fenêtre.');
add('Safety2 — temporisation','Clock + independent watchdog',TBD,
 'Horloge des timers et surveillance indépendante du contrôleur ; perte/ralentissement/blocage doit provoquer un défaut.',
 'Temps de watchdog compatible avec la durée dangereuse maximale ; couvrir reset, gel logiciel, défaut d’horloge et communications absentes.',
 'Le PC et la boucle principale MCU ne doivent pas être nécessaires au déclenchement des défauts analogiques ou à l’E-stop.');

add('Safety2 — verrouillage','Multi-input OR gate / fault aggregation','Portes logiques compatibles avec les comparateurs',
 'Entrées séparées : REFLECTION_FAULT, VOLTAGE_FAULT, POWER_FAULT, BURST_FAULT, DUTY_FAULT, E_STOP_FAULT, SUPPLY / TEMP_FAULT et SELF_TEST_FAULT.',
 'Une seule sortie TRIP alimente les entrées SET des latches ; fan-out dimensionné. Les sorties de détecteurs ne sont pas câblées directement ensemble.',
 'Toute entrée active doit déclencher ; vérifier logique active haut/bas, rappel et état hors alimentation.',
 'La détection et l’OR communs du schéma sont des causes communes de panne ; architecture à compléter avant de revendiquer une indépendance de sécurité.');
for(const id of [1,2])add('Safety2 — verrouillage',`Fault latch ${id}`,'Bascule de défaut à SET prioritaire',
 `Entrée SET : TRIP ; entrée RESET : réarmement manuel qualifié ; sortie STOP_${id}.`,
 'Mémoriser tout défaut jusqu’à action physique et disparition des causes ; pas de réarmement automatique ou par le PC.',
 'État initial inhibé ; une demande de reset simultanée à un défaut doit conserver l’arrêt.',
 `STOP_${id} inhibe directement les 2 canaux du driver PS${id} et informe le contrôleur de transfert.`,
 'Deux latches sur une détection commune ne démontrent pas à eux seuls une redondance complète.');
add('Safety2 — transfert','Hardware transfer controller','Séquenceur matériel à concevoir',
 'Entrées : STOP_1, STOP_2, autorisation d’armement et états diagnostiqués ; sorties distinctes : PS1_ON, PS2_ON, DA_ON, DB_ON.',
 'État normal autorisé : PS1/PS2 ON ; DA/DB OFF. État de défaut visé : PS1/PS2 OFF ; DA/DB ON selon une séquence validée.',
 'Les lignes STOP_1/STOP_2 conservent une inhibition directe des drivers PS1/PS2 ; aucun ordre du séquenceur ne peut la contourner.',
 'Calculer et valider la transition avec ces inhibitions directes : délai ouvert, chevauchement, charge en court-circuit, RF toujours active et énergie résonante.',
 'Ni break-before-make ni make-before-break n’est présumé sûr. Déterminer états intermédiaires, limites de courant/tension, clamps et retard entre commandes.',
 'Objectif étudié : coupure électrique sub-microseconde après commande valide ; délai détecteur + logique + driver + décroissance RF à mesurer séparément.');
add('Safety2 — commande Safety1','Enable logic + output buffer',TBD,
 'Entrées séparées : STOP_1, STOP_2 et ARM_OK ; sortie externe RF_ENABLE vers Safety1.',
 'RF_ENABLE valide seulement si armement autorisé et aucun stop ; sortie bloquante en démarrage, perte de câble ou perte d’alimentation.',
 'Vérifier niveaux, polarité, référence électrique, câblage et immunité RF entre les deux boîtiers.');
add('Safety2 — action complémentaire','Amplifier inhibit buffer / line driver',TBD,
 'Entrée : demande d’arrêt matérielle ; sortie vers la broche GATE/INHIBIT de l’ampli selon son interface exacte.',
 'Vérifier polarité de blanking, tension logique, charge, connecteur et état en fil ouvert. Ne pas imposer 50 mA ou 5 V sans besoin d’interface.',
 'Cette action complète Safety1/PS1/PS2 ; son succès et les protections internes ampli ne sont pas crédités comme unique moyen de coupure.');

add('Safety2 — interlocks','E-stop button + NC loop','Poire ou bouton à contact normalement fermé',
 'Entrée externe : boucle NC surveillée ; sortie du circuit de surveillance : E_STOP_FAULT.',
 'Ouverture du contact, câble coupé, connecteur retiré ou perte de surveillance → arrêt matériel mémorisé.',
 'Action indépendante du PC ; définir courant de boucle, filtrage anti-rebond, délai et connecteur.',
 'Une boucle NC simple ne détecte pas tous les courts-circuits ; définir le diagnostic et le niveau de tolérance aux défauts requis.');
add('Safety2 — interlocks','Manual reset button','Bouton poussoir NO local',
 'Entrée physique vers le circuit de qualification du reset ; aucun réarmement logiciel autorisé.',
 'Un appui maintenu ne doit pas supprimer une nouvelle faute ni entraîner une reprise automatique.',
 'Le réarmement autorise un nouvel armement ; distinguer réarmement, armement et ordre d’émission.');
add('Safety2 — interlocks','Reset qualification / pre-arm checks',TBD,
 'Entrées : bouton reset, défauts présents, état des alimentations/drivers/charges et tests de coupure ; sortie de reset vers chaque latch.',
 'N’autoriser reset/ARM_OK qu’après disparition des fautes et contrôle de la coupure RF ; TRIP reste prioritaire.',
 'Prévoir un test détectant les pannes des switches et capteurs sans exposer le transducteur/patient. Définir le montage et les seuils de ce test.');
add('Safety2 — interlocks','Residual-RF comparator / timeout',TBD,
 'Entrées : OUTPUT_RF_LEVEL, seuil RF résiduel et état de commande OFF ; sortie vers SELF_TEST_FAULT.',
 'Définir le délai et le niveau admissibles après coupure ; distinguer ring-down normal, fuite capacitive et switch en court-circuit.',
 'Bloquer le réarmement si la RF ne disparaît pas ; ne pas interpréter un capteur débranché comme une extinction confirmée.');
add('Safety2 — interlocks','Temperature sensors + comparators',TBD,
 'Voies de mesure distinctes au minimum pour charge A et switches/dissipateurs ; ajouter charge B si son bilan thermique le nécessite.',
 'Chaque sonde alimente un comparateur de seuil ; agréger les défauts par logique adaptée vers SUPPLY / TEMP_FAULT.',
 'Seuils et hystérésis selon température de jonction/boîtier maximale, inertie thermique et ventilation réelle.',
 'Définir diagnostic de sonde ouverte/court-circuitée et comportement en panne de ventilation.');

add('Safety2 — supervision','Microcontroller','Famille STM32G4 ou équivalent — à sélectionner',
 'Configurer les seuils bornés, lire ADC/statuts et transmettre la télémétrie ; le logiciel ne peut annuler TRIP ou effectuer le reset physique.',
 'Ports : réception commandes PC, émission statuts PC, bus DAC, entrées ADC et états logiques de sécurité.',
 'Watchdog indépendant, contrôles de configuration et démarrage inhibé ; une perte de communication ne doit pas laisser une autorisation indéfinie.',
 'Les limites temporelles alimentent un contrôleur matériel surveillé ; ne pas confondre supervision et chemin de coupure analogique.');
add('Safety2 — supervision','Digital isolator — RX channel','ISO77xx / ADuM ou équivalent adapté',
 'Sens PC → MCU : commandes et consignes. Canal physiquement distinct du retour de statut.',
 'Définir débit, niveaux, état de sortie par défaut et référence de masse ; vérifier la frontière réelle d’isolation.',
 'La cible initiale 3 kV RMS ne suffit pas à démontrer une isolation médicale du système ; tenir compte de distances, alimentation et autres chemins.');
add('Safety2 — supervision','Digital isolator — TX channel','Même famille que le canal RX',
 'Sens MCU → PC : télémétrie et statuts ; défaut de ce canal ne doit pas inhiber la protection matérielle.',
 'Les bus SPI/UART supplémentaires ne sont isolés que s’ils traversent une frontière d’isolation ; déterminer le nombre réel de voies et sens.');
for(const [ch,name] of [[1,'PEAK_LIMIT'],[2,'AVG_POWER_LIMIT']]){
 add('Safety2 — seuils',`DAC channel ${ch} — ${name}`,'DAC multicanal à sélectionner',
  `Entrée : consigne numérique MCU et DAC_REFERENCE ; sortie analogique via limitation matérielle vers ${name}.`,
  'Résolution cible >= 12 bits, 16 bits si le budget d’erreur le justifie ; vérifier plage, offset, INL, dérive et bruit.',
  'Valeur au démarrage et en panne de bus compatible avec inhibition ; bornes matérielles indépendantes de la valeur écrite par logiciel.',
  `Relecture indépendante sur ADC CH${ch} ; désaccord consigne/mesure → défaut et interdiction d’armement.`,
  'Le schéma utilise 2 sorties DAC distinctes. L’ancien objectif 4 canaux n’est à maintenir que si deux seuils supplémentaires sont réellement ajoutés.');
 add('Safety2 — seuils',`Hardware threshold limit CH${ch}`,TBD,
  `Entrée : sortie DAC CH${ch} ; sortie ${name} vers le comparateur et la relecture ADC.`,
  'Plafond absolu et comportement en ouverture/court-circuit à définir ; aucune consigne logicielle ne doit dépasser l’enveloppe autorisée.',
  'Inclure tolérances, dérive et pannes de référence dans le seuil effectif.');
 add('Safety2 — relecture',`ADC input CH${ch} — ${name}`,'ADC MCU ou convertisseur externe adapté',
  `Entrée analogique indépendante ${name} après limitation matérielle ; sortie numérique vers MCU readback ${ch}.`,
  'Résolution cible >= 12 bits ; plage et précision suffisantes pour détecter un seuil erroné ; protéger l’entrée et définir temps de stabilisation.',
  'Vérifier qu’une référence commune DAC/ADC ne masque pas une dérive dangereuse ; prévoir un contrôle indépendant si nécessaire.');
}
add('Safety2 — seuils','Stable voltage reference','Référence de tension à sélectionner',
 'Sortie DAC_REFERENCE vers les entrées de référence des deux canaux DAC.',
 'Objectif initial de dérive < 5 ppm/°C à confronter au budget d’erreur global ; bruit, précision initiale, charge et découplage à spécifier.',
 'Détecter les défauts pouvant relever les seuils ; définir un état inhibé si la référence est absente ou hors plage.');
add('Safety2 — télémétrie','Additional ADC input channels','Nombre final à établir dans le pinout MCU',
 'Prévoir des entrées distinctes pour FORWARD_LEVEL, REVERSE_LEVEL, PEAK_LEVEL, OUTPUT_RF_LEVEL, températures et rails utiles.',
 'Définir acquisition, filtres, impédance source, multiplexage et protection de chaque entrée ; ne pas charger les voies de comparateurs rapides.',
 'La télémétrie peut être plus lente que la protection analogique ; ne pas créditer la fréquence de lecture PC comme délai d’arrêt.');

add('Alimentation','Isolated AC/DC power supply','Famille Traco TPP / Recom Medical ou équivalent — à qualifier',
 'Fournir les rails de contrôle, capteurs et DC/DC de grille selon le bilan de puissance réel.',
 'Les rails historiques +5 V, -5 V, +12 V sont à confirmer ; ajouter les rails logiques et de grille nécessaires sans dépasser les limites des composants.',
 'Si alimentation secteur dans l’équipement au contact du patient : choisir les moyens de protection et courants de fuite adaptés à l’architecture ; un module 2 MOPP seul ne qualifie pas le boîtier entier.',
 'Vérifier isolation, terre/châssis, connexions RF/PC, filtrage EMI, démarrage et coupure.');
add('Safety2 — alimentation','Floating DC/DC gate supplies','8 domaines flottants pour l’approche 4 switches à double grille',
 'Un domaine local par canal gate/source : PS1 CH1/CH2, PS2 CH1/CH2, DA CH1/CH2 et DB CH1/CH2 ; réalisation possible par alimentations multi-sorties correctement isolées.',
 'Vérifier tension isolée répétitive, capacités inter-enroulements, bruit RF, CMTI, isolement entre domaines et découplage local.',
 'Tension de sortie, régulation et transitoires compatibles avec le transistor et l’UVLO du driver ; pas de simple masse commune aux deux sources.');
add('Safety2 — alimentation','Rail supervisors / driver UVLO',TBD,
 'Surveiller les rails de contrôle et les domaines de grille pertinents ; produire défaut alimentation et DRIVER_SUPPLY_OK.',
 'Une tension indéfinie doit inhiber PS1/PS2 ; coordonner la perte d’un seul rail avec les commandes de décharge.',
 'Vérifier montée/descente, ordre d’alimentation et absence de commande parasite ; inclure court-circuit d’un domaine et perte du superviseur.');
add('Safety2 — alimentation','Hold-up energy / power-loss fallback',TBD,
 'Définir la réaction à la perte totale d’énergie de commande : PS1/PS2 bloqués ; une branche DA/DB normalement OFF ne reste pas automatiquement conductrice.',
 'Dimensionner maintien d’énergie pour drivers/séquenceur de décharge et/ou solution passive de repli selon le temps nécessaire et l’ampli encore actif.',
 'Surveiller disponibilité et vieillissement du stockage ; aucun armement si l’énergie requise n’est pas disponible.');

add('Chaîne RF externe','LC matching network',TBD,
 'Entrée nominale 50 ohms depuis Safety2 RF OUT ; sortie adaptée à l’impédance réelle du câble/piezo à la fréquence utilisée.',
 'Mesurer l’impédance complexe et le facteur de qualité selon fréquence, milieu et charge ; ne pas supposer un accord unique couvrant 200 kHz–2 MHz.',
 'Dimensionner inductances, condensateurs, tension, courant, pertes et énergie stockée ; modèle nécessaire pour charge B et clamps.',
 'Définir si une mesure tension/courant directement au transducteur est nécessaire ; les capteurs avant LC ne suffisent pas à déduire toutes ses contraintes.');
add('Chaîne RF externe','RF cable / connectors / enclosure',TBD,
 'Connectique et coaxiaux 50 ohms sur le trajet nominal ; tenue au pire cas tension/courant, pertes et réflexions incluses.',
 'Prendre en compte la longueur électrique, connecteur débranché, contacts intermittents et impédance de retour.',
 'Blindage, séparation RF/mesure/commande, distances de sécurité et dissipation à prévoir ; identifier RF RETURN et terre de protection.',
 'Points de test protégés pour sondes adaptées à la tension RF ; accès séparés aux signaux de mesure et aux commandes.');
add('Chaîne RF externe','Ultrasound transducer','BrainSonix mono-élément — matériel présent selon inventaire',
 'Distance focale annoncée dans l’inventaire : 35 mm ; confirmer modèle exact, fréquence de travail et limites fabricant.',
 'Caractériser impédance, puissance admissible, échauffement et ring-down avec câble et adaptation utilisés.',
 'Corréler limites électriques et émission acoustique par calibration ; fixer les consignes du protocole avant usage.');
add('Option hors coupure rapide','Mechanical RF relay','Option de coupure secondaire différée — non figée',
 'Conservé comme option issue du TODO initial ; absent du chemin rapide de la révision graphique.',
 'Position, tension/courant, puissance CW et comportement de contact à qualifier. L’ancien minimum 100 W est inférieur à la base provisoire 120 W.',
 'Ouverture après extinction/état sûr vérifié selon séquence validée ; ne pas utiliser un relais milliseconde comme protection initiale.',
 'Les anciennes références et l’objectif < 10 ms ne sont pas approuvés ; qualification en commutation réelle requise si l’option est retenue.');
add('Validation système','Acceptance measurements / fault tests','Banc RF avec charges et instrumentation adaptés',
 'Mesurer délai physique → détection, détection → commande, commande → RF résiduelle et extinction acoustique séparément ; fixer niveaux et critères de réussite.',
 'Qualifier ON/OFF, pertes, fuite RF, température et transitoires sur la bande, aux charges adaptées/ouvertes/court-circuitées et toute phase pertinente.',
 'Essais de défaut : PS1 ou PS2 en court-circuit, charge absente, capteur défaillant, MCU/horloge bloqués, perte d’un rail, E-stop ouvert et reset maintenu.',
 'Vérifier tolérance aux défauts communs de la détection/OR/alimentation ; ne pas déduire une indépendance complète du seul nombre de switches.',
 'Seuils de puissance, duty, durée et température dérivés du protocole validé ; aucune conformité patient déduite uniquement de la présence de ces composants.');

const rows=[header];
for(const b of blocks){
 if(!b.requirements.length)throw Error('Missing requirement');
 b.requirements.forEach((r,i)=>rows.push(i===0?[b.group,b.component,b.reference,r]:['','','',r]));
}
rows.push(['','','',''],...inventory);
const backupDir=path.join(root,'docs','archive');await fs.mkdir(backupDir,{recursive:true});
const backup=path.join(backupDir,'todo - Feuille 1.before-2026-10-07.csv');
try{await fs.writeFile(backup,original,{encoding:'utf8',flag:'wx'});}catch(e){if(e.code!=='EEXIST')throw e;}
// CSV has no stored column formatting. Render only a representative check view.
sheet.getUsedRange().clear({applyTo:'contents'});
sheet.getRange(`A1:D${rows.length}`).values=rows;
wb.recalculate();
const actual=sheet.getRange(`A1:D${rows.length}`).values.map(r=>r.map(v=>v??''));
if(JSON.stringify(actual)!==JSON.stringify(rows))throw Error('Cell value roundtrip changed content');
const escapeCSV=v=>/[",\r\n]/.test(v)?'"'+v.replaceAll('"','""')+'"':v;
const csv=actual.map(r=>r.map(v=>escapeCSV(String(v))).join(',')).join('\r\n')+'\r\n';
// UTF-8 BOM helps Excel identify accented French text; four-column CSV template is unchanged.
await fs.writeFile(target,'\uFEFF'+csv,'utf8');
const reread=await Workbook.fromCSV((await fs.readFile(target,'utf8')).replace(/^\uFEFF/,''),{sheetName:'Check'});
const saved=reread.worksheets.getItem('Check').getRange(`A1:D${rows.length}`).values.map(r=>r.map(v=>v??''));
if(JSON.stringify(saved)!==JSON.stringify(rows))throw Error('Saved CSV differs from authored rows');
const out=path.join(root,'docs','schemas','todo-review.png');
sheet.getRange(`A1:D${Math.min(rows.length,18)}`).format.font={name:'Arial',size:10};
for(const [col,width] of [['A',180],['B',245],['C',270],['D',950]])sheet.getRange(`${col}1:${col}18`).format.columnWidthPx=width;
sheet.getRange('A1:D18').format.wrapText=true;
sheet.getRange('A1:D18').format.autofitRows();
sheet.getRange('A1:D1').format.font={name:'Arial',size:10,bold:true};
try{const preview=await wb.render({sheetName:'TODO',range:'A1:D18',scale:1,format:'png'});await fs.writeFile(out,new Uint8Array(await preview.arrayBuffer()));}catch(e){console.log('Preview unavailable: '+e.message);}
console.log(JSON.stringify({file:target,componentBlocks:blocks.length,requirementRows:blocks.reduce((n,b)=>n+b.requirements.length,0),totalRows:rows.length,columns:4,inventoryPreserved:true,roundtripVerified:true,backup}));
