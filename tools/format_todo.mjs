import fs from 'node:fs/promises';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath, pathToFileURL } from 'node:url';
const req=createRequire('~/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/runtime.cjs');
const {Workbook,SpreadsheetFile}=await import(pathToFileURL(req.resolve('@oai/artifact-tool')).href);
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const csvPath=path.join(root,'todo - Feuille 1.csv');
const original=await fs.readFile(csvPath,'utf8');
const input=await Workbook.fromCSV(original.replace(/^\uFEFF/,''),{sheetName:'TODO'});
const inputRows=input.worksheets.getItem('TODO').getUsedRange().values;
const blocks=[];let inventory=[];
for(let i=1;i<inputRows.length;i++){
 const r=inputRows[i].map(v=>v??'');
 if(r[0]==='Matériel déjà présent :'){inventory=inputRows.slice(i).map(r=>r.map(v=>v??''));break;}
 if(r[1])blocks.push({group:r[0],component:r[1],reference:r[2],prior:[]});
 if(r[3]&&blocks.length)blocks.at(-1).prior.push(r[3]);
}
const concise={
 'Design basis / worst-case RF':[
  'Bande RF : 200 kHz–2 MHz.','Impédance nominale : 50 Ω.','Base provisoire : 120 W CW ; maximum réel à confirmer.',
  'Priorité : patient, puis amplificateur.','Défaut à couvrir : réflexion totale, toute phase.','Défauts de charge : ouvert et court-circuit.',
  'Supposer l’ampli toujours actif après le défaut.','À 120 W : 77,46 V RMS ; 109,54 V crête incidents.',
  'À 120 W : 1,55 A RMS ; 2,19 A crête incidents.','Réflexion totale : jusqu’à 219,09 V crête localement.',
  'Réflexion totale : jusqu’à 4,38 A crête localement.','Ajouter les marges et surtensions de commutation.',
  'Calculer séparément les contraintes du LC/piezo.','À 100 W / 50 Ω : 70,71 V RMS ; 100 V crête.',
  'Aucun atténuateur permanent dans la voie de puissance.'
 ],
 'Safety1 / Safety2 interfaces':[
  'Safety1 RF IN : générateur.','Safety1 RF OUT : entrée ampli.','Safety1 commande : RF_ENABLE depuis Safety2.','Safety1 alimentation : DC POWER.',
  'Safety2 RF IN : sortie ampli.','Safety2 RF OUT : réseau LC / transducteur.','Safety2 entrées : E-stop, reset et alimentation.',
  'Safety2 supervision : liaison PC isolée.','Safety2 sortie : RF_ENABLE vers Safety1.','Safety2 sortie complémentaire : INHIBIT ampli.',
  'Ports homonymes : même signal entre pages.','RF RETURN : retour coaxial, distinct de la terre.',
  'Références candidates : qualification à effectuer.'
 ],
 'Waveform generator':[
  'Fréquence réglable : 200 kHz–2 MHz.','Amplitude compatible avec Safety1 et l’ampli.','Nombre de cycles / durée de burst réglables.',
  'PRF et duty cycle réglables.','Documenter amplitude maximale et transitoires.','Couvrir la panne AWG en émission continue.'
 ],
 'RF power amplifier':[
  'Interface RF nominale : 50 Ω.','Maximum provisoire de dimensionnement : 120 W.','Confirmer le maximum réel et ses tolérances.',
  'Vérifier l’interface externe GATE / INHIBIT.','Aucune protection interne créditée pour la sécurité.',
  'Déterminer la tenue à la première réflexion.','Ne pas supposer le succès de l’inhibit.'
 ],
 'Absorptive RF switch':[
  '1 voie RF : générateur → ampli.','Bande : 200 kHz–2 MHz ; impédance : 50 Ω.','RF_ENABLE = 1 : transmission autorisée.',
  'RF_ENABLE = 0 : transmission bloquée.','Démarrage / fil ouvert / perte de rail : bloqué.','Terminaison côté AWG en état bloqué.',
  'Vérifier le comportement absorptif hors tension.','Tenue en puissance : maximum AWG + transitoires.',
  'Fixer puis mesurer pertes ON et isolation OFF.','Qualifier distorsion et délai de coupure.'
 ],
 '50-ohm termination':[
  'Terminer le générateur lorsque Safety1 bloque.','Impédance : 50 Ω sur 200 kHz–2 MHz.','Dissiper toute la puissance AWG.',
  'Tenir les transitoires et l’échauffement.','Vérifier le fonctionnement hors alimentation.'
 ],
 'AND gate / enable logic':[
  'Entrée 1 : RF_ENABLE.','Entrée 2 : SUPPLY_OK local.','Sortie : commande du buffer Safety1.',
  'Autoriser uniquement si les deux entrées sont valides.','Rappels électriques vers l’inhibition.',
  'Vérifier niveaux logiques et délai maximal.'
 ],
 'Logic buffer / driver':[
  'Entrée : sortie de la porte AND.','Sortie : ENABLE du switch Safety1.','Adapter niveaux, polarité et courant.',
  'Aucune impulsion ON au démarrage / arrêt.','Inclure son délai dans le budget de coupure.'
 ],
 'Supply monitor':[
  'Entrée : rail local Safety1.','Sortie : SUPPLY_OK vers la porte AND.','Sous-tension / rail absent : inhibition.',
  'Seuil avant la zone de fonctionnement indéfinie.','Vérifier hystérésis et séquence des rails.'
 ],
 'Dual directional coupler':[
  '1 ligne RF principale IN / OUT.','Port de mesure 1 : FORWARD_RF.','Port de mesure 2 : REVERSE_RF.',
  'Bande : 200 kHz–2 MHz.','Cible initiale : ≥ 150 W CW ; tenue à qualifier.','Couplage cible : −30 à −40 dB.',
  'Directivité cible : ≥ 25 dB.','Pertes d’insertion cibles : < 0,2 dB.','Étalonner les deux ports et leurs dérives.',
  'Qualifier réflexion totale, ouvert et court-circuit.','Inclure l’erreur de directivité dans les seuils.'
 ],
 'Peak detector':[
  'Entrée : AMPLIFIER_V_SAMPLE protégé.','Sortie : PEAK_LEVEL.','Mesurer les crêtes RF pertinentes.',
  'Qualifier acquisition, droop et erreur de crête.','Mesurer la réponse aux bursts sur toute la bande.',
  'Ne pas déduire la tension piezo sans modèle du LC.'
 ],
 'Envelope detector':[
  'Entrée : OUTPUT_V_SAMPLE protégé.','Sortie : OUTPUT_RF_LEVEL.','Révéler les fuites RF après coupure.',
  'Fixer sensibilité et seuil résiduel.','Qualifier bruit et temps de décroissance.','Détecter un switch restant en court-circuit.'
 ],
 'Resistor load A / heatsink':[
  'Entrée : nœud A via DA ; retour RF.','Impédance : 50 Ω sur toute la bande.','Absorber toute la puissance CW de l’ampli.',
  'Puissance admissible > maximum ampli confirmé.','Appliquer marge et déclassement thermique.',
  'Dimensionner dissipateur et ventilation.','Surveiller la température de charge.',
  'Diagnostiquer charge absente / défaillante.', 'Interdire l’armement si la charge est indisponible.'
 ],
 'Damping resistor load B':[
  'Branche proposée : nœud B → DB → charge → retour RF.','Position à confirmer avec le modèle LC / câble / piezo.',
  'Résistance à calculer ; 50 Ω non imposés.','Dimensionner pour l’énergie stockée.',
  'Qualifier tension, courant et énergie impulsionnels.','Couvrir les déclenchements répétés.',
  'Mesurer l’amortissement électrique et acoustique.'
 ],
 'Voltage clamps / RC snubbers':[
  'Placement déterminé par le modèle RF réel.','Borner les surtensions de coupure.',
  'Dimensionner énergie et répétition des défauts.','Couvrir charge ouverte / courte et ampli actif.',
  'Vérifier l’impact des capacités parasites.','Ne pas compter sur une avalanche non spécifiée.'
 ],
 'Gate resistors / clamps / pull-downs':[
  '1 réseau par grille : 8 réseaux au total.','Rappel de grille vers l’état OFF.',
  'Limiter oscillations et allumage induit par dv/dt.','Limiter les surtensions gate/source.',
  'Boucle gate/source courte, retour dédié.','Valeurs à calculer puis mesurer.'
 ],
 'Reflection ratio comparators + scaling':[
  'Entrée 1 : REVERSE_LEVEL.','Entrée 2 : FORWARD_LEVEL.','Sortie : REFLECTION_FAULT.',
  'Défaut : P_rev ≥ α × P_fwd.','Définir α avec les erreurs de mesure.',
  'Ramener les deux mesures à une échelle de puissance.','Ajouter une limite absolue de puissance inverse.',
  'Définir la règle lorsque P_fwd est faible.','Combiner les sorties par portes logiques.',
  'Qualifier hystérésis, saturation et délai.'
 ],
 'Peak voltage comparator':[
  'Entrée 1 : PEAK_LEVEL.','Entrée 2 : PEAK_LIMIT.','Sortie : VOLTAGE_FAULT.',
  'Défaut : PEAK_LEVEL > PEAK_LIMIT.','Vérifier offset, mode commun et hystérésis.',
  'Cible initiale : propagation < 20 ns, à qualifier.'
 ],
 'Average-power circuit + comparator':[
  'Entrée de mesure : FORWARD_LEVEL.','Entrée de seuil : AVG_POWER_LIMIT.','Sortie : POWER_FAULT.',
  'Défaut : puissance incidente moyenne > limite.','Fenêtre de moyenne définie par le protocole.',
  'Qualifier bursts, saturation et initialisation.','Ne pas effacer un historique d’exposition pertinent.',
  'Puissance électrique moyenne ≠ puissance acoustique.'
 ],
 'RF-presence comparator':[
  'Entrée 1 : FORWARD_LEVEL.','Entrée 2 : RF_ON_THRESHOLD.','Sortie : RF_PRESENT.',
  'Surveiller la RF réelle après ampli.','Seuil : au-dessus du bruit, sous le niveau dangereux.',
  'Aucun faux OFF entre cycles RF.','Qualifier hystérésis et temps de relâchement.'
 ],
 'Hardware burst timer / anti-CW':[
  'Entrée 1 : RF_PRESENT.','Entrée 2 : BURST_TIME_LIMIT.','Sortie : BURST_FAULT.',
  'Défaut : durée RF continue > limite.','Limite déterminée par le protocole.',
  'Un nouveau trigger ne repousse pas le plafond.','Un monostable réarmable seul ne suffit pas.',
  'Définir la durée OFF nécessaire au réarmement.', 'Qualifier résolution et tolérance d’horloge.'
 ],
 'Sliding-duty-cycle counter / accumulator':[
  'Entrée de mesure : RF_PRESENT.','Consignes : DUTY_LIMIT et durée de fenêtre.','Sortie : DUTY_FAULT.',
  'Calcul sur une fenêtre réellement glissante.','Limite thermique dérivée du protocole validé.',
  'Aucun plafond universel de duty cycle retenu.','La règle ITRUSST 30 s ne fixe pas seule un duty.',
  'Conserver l’historique après arrêt / reprise.','Tester les rafales aux frontières de fenêtre.'
 ],
 'Clock + independent watchdog':[
  'Horloge définie pour les contrôleurs temporels.','Surveillance indépendante du contrôleur.',
  'Horloge absente / ralentie ou blocage → défaut.','Délai watchdog compatible avec le risque.',
  'Arrêt analogique et E-stop indépendants du PC.'
 ],
 'Multi-input OR gate / fault aggregation':[
  'Entrées distinctes pour chaque signal FAULT.',
  'Inclure réflexion, tension, puissance, burst et duty.','Inclure E-stop, rails, température et autotest.',
  'Une faute quelconque → sortie TRIP.','TRIP alimente les entrées SET des deux latches.',
  'Ne pas relier directement des sorties push-pull.','Vérifier polarité, rappels et fan-out.',
  'Traiter l’OR et les capteurs communs comme cause commune.'
 ],
 'Hardware transfer controller':[
  'Entrées : STOP_1, STOP_2, ARM_OK et diagnostics.','Sortie 1 : PS1_ON.','Sortie 2 : PS2_ON.',
  'Sortie 3 : DA_ON.','Sortie 4 : DB_ON.','Normal : PS1/PS2 ON ; DA/DB OFF.',
  'Défaut visé : PS1/PS2 OFF ; DA/DB ON.',
  'STOP_1/2 inhibent les drivers PS1/2 directement.','Le séquenceur ne peut annuler un STOP.',
  'Calculer délai ouvert et chevauchement des branches.','Aucune séquence de bascule présumée sûre.',
  'Qualifier tout état avec ampli actif et charge résonante.',
  'Cible étudiée : coupure < 1 µs après ordre valide.', 'Mesurer séparément détection et extinction acoustique.'
 ],
 'Enable logic + output buffer':[
  'Entrée 1 : STOP_1.','Entrée 2 : STOP_2.','Entrée 3 : ARM_OK.','Sortie : RF_ENABLE vers Safety1.',
  'Autoriser seulement si armé et sans STOP.','Rail absent / câble coupé / démarrage → inhibition.',
  'Vérifier polarité, niveaux et immunité RF.'
 ],
 'Amplifier inhibit buffer / line driver':[
  'Entrée : arrêt matériel.','Sortie : GATE / INHIBIT ampli.',
  'Vérifier polarité et interface électrique exacte.','Définir l’état en câble ouvert.',
  'Action complémentaire ; aucun succès présumé.'
 ],
 'E-stop button + NC loop':[
  'Contact normalement fermé, boucle surveillée.','Sortie de surveillance : E_STOP_FAULT.',
  'Contact ouvert / câble coupé → défaut mémorisé.','Perte de surveillance → défaut.',
  'Déclenchement indépendant du PC.','Définir courant de boucle et anti-rebond.',
  'Diagnostiquer les courts-circuits selon le risque.'
 ],
 'Manual reset button':[
  'Bouton poussoir NO physique et local.','Sortie vers la qualification du reset.',
  'Aucun réarmement par logiciel.','Un appui maintenu ne masque pas une nouvelle faute.',
  'Reset, armement et émission sont distincts.'
 ],
 'Reset qualification / pre-arm checks':[
  'Entrées : reset, fautes et états matériels.','Sortie RESET vers chaque latch.',
  'Autoriser uniquement après disparition des défauts.','Vérifier rails, drivers et charges.',
  'Vérifier la coupure RF avant armement.','TRIP reste prioritaire sur RESET.',
  'Autotest sans exposition dangereuse du transducteur.'
 ],
 'Residual-RF comparator / timeout':[
  'Entrée de mesure : OUTPUT_RF_LEVEL.','Entrées : seuil résiduel et commande OFF.',
  'Sortie : SELF_TEST_FAULT.','Fixer niveau et délai RF admissibles après coupure.',
  'Distinguer ring-down, fuite OFF et switch en court-circuit.',
  'RF persistante → réarmement interdit.','Capteur coupé ≠ extinction confirmée.'
 ],
 'Temperature sensors + comparators':[
  'Canal thermique dédié à la charge A.','Canal thermique dédié aux switches / dissipateurs.',
  'Ajouter un canal charge B si nécessaire.','Un comparateur par seuil thermique.',
  'Sorties agrégées vers SUPPLY / TEMP_FAULT.','Seuils fondés sur le bilan thermique réel.',
  'Diagnostiquer sonde ouverte / courte.','Couvrir la panne de ventilation.'
 ],
 'Microcontroller':[
  'Configurer les seuils matériels bornés.','Lire mesures et états de sécurité.',
  'Liaison PC : commandes RX et statuts TX.','Interfaces locales : DAC, ADC et logique.',
  'Aucun effacement logiciel de TRIP.', 'Démarrage inhibé et watchdog indépendant.',
  'Définir l’arrêt en perte de communication.'
 ],
 'Digital isolator — RX channel':[
  'Sens : PC → MCU ; commandes / consignes.', 'Canal distinct du retour TX.',
  'Définir débit, niveaux et état par défaut.', 'Dimensionner l’isolation à la frontière réelle.',
  '3 kV RMS seuls ne prouvent pas la sécurité médicale.'
 ],
 'Digital isolator — TX channel':[
  'Sens : MCU → PC ; télémétrie / statuts.','Défaut TX sans effet sur la coupure matérielle.',
  'Isoler les autres bus seulement aux frontières utiles.','Compter chaque voie et son sens.'
 ],
 'Stable voltage reference':[
  'Sortie : DAC_REFERENCE vers les deux canaux DAC.', 'Cible initiale de dérive : < 5 ppm/°C.',
  'Précision et bruit selon le budget d’erreur.', 'Vérifier charge et découplage.',
  'Référence absente / erronée → inhibition.'
 ],
 'Additional ADC input channels':[
  'Entrées séparées : FORWARD_LEVEL et REVERSE_LEVEL.', 'Entrées séparées : PEAK_LEVEL et OUTPUT_RF_LEVEL.',
  'Entrées supplémentaires : températures et rails.', 'Définir filtres, protection et acquisition par voie.',
  'Ne pas charger les comparateurs rapides.', 'La télémétrie n’est pas le chemin de coupure.'
 ],
 'Isolated AC/DC power supply':[
  'Dimensionner les rails selon le bilan réel.', 'Confirmer +5 V, −5 V, +12 V et rails supplémentaires.',
  'Choisir protection secteur / fuite pour l’architecture.', 'Un module 2 MOPP ne qualifie pas tout le boîtier.',
  'Vérifier terre, châssis et chemins RF / PC.', 'Qualifier EMI, démarrage et coupure.'
 ],
 'Floating DC/DC gate supplies':[
  '8 domaines flottants : 2 par switch.', 'Chaque domaine référencé à sa source locale.',
  'Pas de masse commune entre sources RF distinctes.', 'Vérifier isolation répétitive et entre domaines.',
  'Limiter capacités parasites et bruit RF.', 'Rails compatibles avec grilles et UVLO.',
  'Découplage local par driver.'
 ],
 'Rail supervisors / driver UVLO':[
  'Surveiller rails de contrôle et de grille.', 'Sortie de statut : DRIVER_SUPPLY_OK.',
  'Sous-tension → PS1/PS2 inhibés.', 'Coordonner l’arrêt avec les charges de décharge.',
  'Qualifier perte d’un seul domaine.', 'Aucune commande parasite pendant les transitions.'
 ],
 'Hold-up energy / power-loss fallback':[
  'Perte d’énergie : PS1/PS2 doivent bloquer.', 'DA/DB OFF ne connectent pas leurs charges.',
  'Prévoir maintien d’énergie ou repli passif.', 'Dimensionner pour l’ampli potentiellement actif.',
  'Surveiller stockage disponible et vieillissement.', 'Énergie insuffisante → armement interdit.'
 ],
 'LC matching network':[
  'Entrée nominale : 50 Ω depuis Safety2.', 'Sortie adaptée au câble / piezo réel.',
  'Mesurer impédance complexe et facteur de qualité.', 'Accord à définir selon fréquence et milieu.',
  'Dimensionner L/C en tension, courant et pertes.', 'Calculer l’énergie stockée.',
  'Modèle nécessaire pour charge B et protections.', 'Décider des capteurs directement au transducteur.'
 ],
 'RF cable / connectors / enclosure':[
  'Coax / connecteurs adaptés à la ligne 50 Ω.', 'Tenue au pire cas tension et courant.',
  'Modéliser longueur électrique et retours.', 'Couvrir débranchement et contacts intermittents.',
  'Séparer RF, mesures et commandes.', 'Identifier retour RF et terre.',
  'Prévoir blindage et dissipation.', 'Points de test protégés et accessibles.'
 ],
 'Ultrasound transducer':[
  'Confirmer modèle, fréquence et limites fabricant.', 'Inventaire : BrainSonix mono-élément, foyer 35 mm.',
  'Mesurer impédance avec câble et adaptation.', 'Qualifier puissance, température et ring-down.',
  'Calibrer le lien électrique / acoustique.', 'Fixer les limites du protocole avant usage.'
 ],
 'Mechanical RF relay':[
  'Option de coupure secondaire différée.', 'Absent du chemin de coupure rapide.',
  'Tenue > maximum ampli confirmé.', 'Placement et commutation à qualifier.',
  'Ouvrir seulement selon une séquence sûre validée.', 'Aucune cible < 10 ms approuvée.'
 ],
 'Acceptance measurements / fault tests':[
  'Fixer les critères mesurables avant essais.', 'Mesurer délai phénomène → détection.',
  'Mesurer délai détection → commande.', 'Mesurer délai commande → RF résiduelle.',
  'Mesurer séparément extinction acoustique.', 'Qualifier pertes ON, fuite OFF et température.',
  'Tester ouvert / court-circuit / toute phase pertinente.', 'Tester PS1 et PS2 en court-circuit séparément.',
  'Tester charge absente et capteur défaillant.', 'Tester MCU / horloge bloqués et perte de rail.',
  'Tester E-stop ouvert et reset maintenu.', 'Analyser les défauts communs.',
  'Dériver les seuils du protocole validé.'
 ]
};
function requirements(b){
 if(concise[b.component])return concise[b.component];
 const c=b.component;
 if(c==='Fixed RF attenuator'){
  const f=b.group.endsWith('1');return [
   `Entrée : ${f?'FORWARD_RF':'REVERSE_RF'}.`,'1 atténuateur par canal de mesure.','Impédance : 50 Ω ; bande : 200 kHz–2 MHz.',
   'Atténuation calculée selon le détecteur.','À 120 W / −30 dB : 0,12 W idéalement couplés.',
   'À 120 W / −40 dB : 0,012 W idéalement couplés.','Ajouter saturation, transitoires et marge.',
   'Tolérance cible : ±0,2 dB.','Puissance à dimensionner ; pas dans la voie utile.'
  ];
 }
 if(c==='RF power detector'){
  const f=b.group.endsWith('1');return [
   `Entrée : ${f?'FORWARD_RF':'REVERSE_RF'} atténué.`,`Sortie : ${f?'FORWARD_LEVEL':'REVERSE_LEVEL'}.`,
   'Bande réelle : 200 kHz–2 MHz.','Plage adaptée aux niveaux et aux bursts.',
   'Calibrer la sortie sur une échelle de puissance.','Qualifier délai, bruit, dérive et saturation.',
   'Boîtier double : 2 canaux distincts.', 'Analyser les pannes communes du boîtier.'
  ];
 }
 if(c==='RF voltage divider'){
  const a=b.group.endsWith('3');return [
   `Entrée : nœud ${a?'A, avant PS1/PS2':'B, après PS1/PS2'}.`,`Sortie : ${a?'AMPLIFIER_V_SAMPLE':'OUTPUT_V_SAMPLE'}.`,
   'Bande : 200 kHz–2 MHz.','Charge sur la ligne à minimiser.', 'Cible initiale : impédance > 5 kΩ.',
   'Tenue : 219,09 V crête + surtensions + marge.', 'Dimensionner distances, tensions et pertes.',
   'Calibrer rapport et erreur sur toute la bande.'
  ];
 }
 if(c==='Input protection + buffer'){
  const a=b.group.endsWith('3');return [
   `Entrée : ${a?'AMPLIFIER_V_SAMPLE':'OUTPUT_V_SAMPLE'}.`,`Sortie : détecteur ${a?'de crête':'d’enveloppe'}.`,
   'Limiter le niveau sans charger la ligne RF.', 'Vérifier capacité parasite et bande passante.',
   'Qualifier récupération après surcharge.', 'Détecter perte de rail et rupture de capteur.'
  ];
 }
 if(c.startsWith('Bidirectional power switch')){
  const id=c.slice(-3);const stop=id==='PS1'?'STOP_1':'STOP_2';return [
   `${id} : interrupteur série de la voie RF.`,`Commande : ${id}_ON.`,`Inhibition prioritaire : ${stop}.`,
   'Bloquer et conduire les deux polarités RF.', 'Normally OFF hors alimentation.', 'Bande à qualifier : 200 kHz–2 MHz.',
   'Tenue à qualifier : 120 W CW et réflexion totale.', '2 grilles / 2 références de source séparées.',
   'Qualifier pertes ON, fuite OFF et distorsion.', '650 V / faible R_ON seuls ne qualifient pas la RF.',
   'Couvrir le court-circuit de l’autre switch.', 'Analyser les pannes communes des commandes.'
  ];
 }
 if(c.startsWith('Bidirectional load switch')){
  const id=c.slice(-2);return [
   `${id} : branche de charge ${id.at(-1)}.`,`Commande : ${id}_ON.`, '2 canaux de commande de grille.',
   'Normal : OFF ; défaut visé : ON.', 'Respecter la séquence de transfert validée.',
   'Qualifier courant, énergie et température.', 'Conduction hors tension non garantie.',
   'Prévoir maintien d’énergie ou repli.'
  ];
 }
 if(c.startsWith('Isolated gate driver')){
  const id=c.split(' ')[3];return [
   `Commande commune CH1/CH2 : ${id}_ON.`, 'CH1 OUT → gate 1 / source 1.', 'CH2 OUT → gate 2 / source 2.',
   id.startsWith('PS')?`DISABLE CH1/CH2 : ${id==='PS1'?'STOP_1':'STOP_2'}.`:'ENABLE : DRIVER_SUPPLY_OK.',
   '1 alimentation flottante par canal.', '8 canaux au total pour les 4 switches.',
   'Vérifier isolation, CMTI et capacités parasites.', 'Adapter tension de grille, courant et UVLO.',
   'Candidat Renesas : grille recommandée à 9 V.', 'Qualifier délais maximaux et dispersion.',
   '33 ns typiques ne garantissent pas l’arrêt global.', 'Aucune activation parasite au démarrage.'
  ];
 }
 if(c.startsWith('Fault latch')){
  const id=c.at(-1);return [
   'Entrée SET : TRIP.', 'Entrée RESET : bouton manuel qualifié.', `Sortie : STOP_${id}.`,
   'SET prioritaire sur RESET.', 'Défaut conservé jusqu’au réarmement physique.', 'Démarrage en état inhibé.',
   `STOP_${id} inhibe directement PS${id} CH1/CH2.`, 'Deux latches ne prouvent pas l’indépendance.'
  ];
 }
 if(c.startsWith('DAC channel')){
  const id=c.match(/channel (\d)/)[1];const name=id==='1'?'PEAK_LIMIT':'AVG_POWER_LIMIT';return [
   `CH${id} IN : consigne MCU.`, 'REF IN : DAC_REFERENCE.', `CH${id} OUT : ${name} après limitation.`,
   'Résolution cible : ≥ 12 bits.', '16 bits si le budget d’erreur le justifie.', 'Qualifier plage, bruit et dérive.',
   'Démarrage / bus défaillant : état inhibé.', `Relecture par ADC CH${id}.`,
   '2 sorties DAC requises dans le schéma actuel.'
  ];
 }
 if(c.startsWith('Hardware threshold limit')){
  const id=c.at(-1);return [
   `Entrée : DAC CH${id}.`,`Sortie : ${id==='1'?'PEAK_LIMIT':'AVG_POWER_LIMIT'}.`,
   'Fixer un plafond absolu indépendant du logiciel.', 'Couvrir ouverture et court-circuit du circuit.',
   'Inclure tolérances et dérive dans le seuil.'
  ];
 }
 if(c.startsWith('ADC input CH')){
  const id=c.match(/CH(\d)/)[1];return [
   `CH${id} IN : ${id==='1'?'PEAK_LIMIT':'AVG_POWER_LIMIT'} après limitation.`,`CH${id} OUT : MCU readback ${id}.`,
   'Résolution cible : ≥ 12 bits.', 'Protéger l’entrée et qualifier la précision.',
   'Définir le temps de stabilisation.', 'Ne pas masquer une dérive DAC / ADC commune.'
  ];
 }
 throw Error('No concise requirements for '+c);
}
// Preserve traceability without treating source URLs as requirements.
for(const b of blocks){
 b.requirements=requirements(b);
 const urls=[...new Set(b.prior.flatMap(s=>s.match(/https:\/\/\S+/g)??[]))];
 b.sources=urls.join('\n');
}
const rows=[inputRows[0]];const spans=[];
for(const b of blocks){
 const start=rows.length+1;
 b.requirements.forEach((r,i)=>rows.push([i===0?b.group:'',i===0?b.component:'',i===0?b.reference:'',r]));
 spans.push({start,end:rows.length,b});
}
rows.push(['','','',''],...inventory);
const wb=Workbook.create();const s=wb.worksheets.add('TODO');
s.getRange(`A1:D${rows.length}`).values=rows;
s.showGridLines=false;
const used=s.getRange(`A1:D${rows.length}`);
used.format.font={name:'Arial',size:10,color:'#203346'};
used.format.wrapText=true;used.format.verticalAlignment='center';used.format.rowHeight=27;
for(const [col,width] of [['A',195],['B',270],['C',285],['D',635]])s.getRange(`${col}1:${col}${rows.length}`).format.columnWidthPx=width;
s.getRange('A1:D1').format={fill:'#203346',font:{name:'Arial',size:10,bold:true,color:'#FFFFFF'},rowHeight:40,wrapText:true,verticalAlignment:'center'};
s.freezePanes.freezeRows(1);
for(let i=0;i<spans.length;i++){
 const {start,end,b}=spans[i];
 for(const col of ['A','B','C'])s.mergeCells(`${col}${start}:${col}${end}`);
 s.getRange(`A${start}:C${end}`).format.fill=i%2===0?'#F0F4F7':'#FFFFFF';
 s.getRange(`B${start}`).format.font={name:'Arial',size:10,bold:true,color:'#203346'};
 s.getRange(`A${start}:D${start}`).format.borders={top:{style:'thin',color:'#AEBCC9'}};
 s.getRange(`D${start}:D${end}`).format.borders={left:{style:'thin',color:'#D8E0E6'}};
 if(b.sources)wb.notes.add({id:`TODO:C${start}`,target:{cell:{sheetName:'TODO',sheetId:s.sheetId,address:`C${start}`}},authorId:'',createdAt:'',body:{plainText:b.sources}});
}
wb.notes.add({id:'TODO:A1',target:{cell:{sheetName:'TODO',sheetId:s.sheetId,address:'A1'}},authorId:'',createdAt:'',body:{plainText:'Sources: docs/schemas/pipeline-securite.html (pages 1–8), docs/suivi_projet.md, original brief. Concise version; suggested references remain candidates.'}});
const invRow=rows.length-inventory.length+1;
s.getRange(`A${invRow}:D${invRow}`).format.font={name:'Arial',size:10,bold:true,color:'#203346'};
for(let r=invRow;r<=rows.length;r++)s.getRange(`A${r}:D${r}`).format.rowHeight=r===invRow?35:60;
wb.recalculate();
const values=s.getRange(`A1:D${rows.length}`).values.map(r=>r.map(v=>v??''));
if(JSON.stringify(values)!==JSON.stringify(rows))throw Error('Merged cells lost populated values');
const previewDir=path.join(root,'docs','schemas');
await fs.mkdir(previewDir,{recursive:true});
for(const [name,range] of [['todo-merged-top','A1:D35'],['todo-merged-switches',`A${spans.find(x=>x.b.component==='Bidirectional power switch PS1').start}:D${spans.find(x=>x.b.component==='Bidirectional power switch PS2').end}`]]){
 const img=await wb.render({sheetName:'TODO',range,scale:1,format:'png'});
 await fs.writeFile(path.join(previewDir,name+'.png'),new Uint8Array(await img.arrayBuffer()));
}
const backup=path.join(root,'docs','archive','todo - Feuille 1.before-merged-2026-10-07.csv');
try{await fs.writeFile(backup,original,{flag:'wx'});}catch(e){if(e.code!=='EEXIST')throw e;}
const output=path.join(root,'todo.xlsx');
await(await SpreadsheetFile.exportXlsx(wb)).save(output);
const quote=v=>/[",\r\n]/.test(v)?'"'+v.replaceAll('"','""')+'"':v;
await fs.writeFile(csvPath,'\uFEFF'+rows.map(r=>r.map(v=>quote(String(v??''))).join(',')).join('\r\n')+'\r\n');
console.log(JSON.stringify({xlsx:output,csv:csvPath,components:blocks.length,requirements:spans.reduce((n,x)=>n+x.b.requirements.length,0),merges:spans.length*3,rows:rows.length,inventoryPreserved:true,valuesVerified:true}));
