> Revision active du 29 octobre 2026 : [architecture simplifiee](architecture_simplifiee_20261029.md), 356 composants, 43 circuits integres. Une seule memoire ARMED, rearmement au bouton ; les anciennes commandes Reset/ARM et relectures paralleles ne s appliquent plus. Les sections datees ci-dessous sont historiques.

# Arrêt sur défaut logiciel STM32 — exigence du 23 octobre 2026

**État actif après clarification du 23/10/2026 :** limites de durée et budgets de temps ON retirés. Protection instantanée J1/J2 conservée ; moyenne analogique de puissance ~10 s sur J1 seule (U59/U51, seuil U60 sur J16/1). Watchdog et verrouillages conservés. 298 composants. Voir [la description actuelle](puissance_moyenne_10s_20261023.md). Les mentions de temporisateurs/budgets ci-dessous décrivent l’état antérieur.

**Dernier état :** U43 devient le seul watchdog ; U2 est retiré. La présence et
les seuils RF sont regroupés, avec bornes matérielles et GPIO isolés. U58/SW2
conservent l'acquittement physique. Voir
[la version simplifiée](simplification_hardware_20261023.md), notamment le
nouveau timeout watchdog maximal 12,65 ms et les hypothèses de calcul.

**Mise à jour hardware :** ajout d'un watchdog à fenêtre câblé, plafonds fixes
J1/J2, limites d'impulsion/train, deux budgets ON indépendants et verrou U58
à acquittement physique SW2. Les détails ci-dessous décrivant les lacunes
antérieures sont remplacés par [l'état du schéma](protections_autonomes_implantation.md).
Le firmware reste à développer ; la cible WD devient une inversion toutes
les 2 ms, sous réserve d'une validation centrale de la surveillance.

Exigence utilisateur : un problème logiciel du STM32 doit provoquer le blank
automatique et empêcher une reprise spontanée. Cette exigence est retenue ;
elle n'est pas considérée comme satisfaite pour tous les modes de panne.

## Chemin matériel déjà prévu

U2 = ADM8316WAY27ARJZR7, watchdog externe alimenté par le 3,3 V de la carte.
J5/5 (PB10) et J9/1 portent WD vers U2/4 ; R3 = 10 kΩ rappelle WD à GND.
U2/1 pilote WD_OK. Sa perte bloque directement U3/ANDOut, puis GATE via
U26/U27 ; elle retire aussi HEALTH_OK via U22 et efface ARMED via U24/U25.
Le retrait d'ARMED retire également l'autorisation SHUTDOWN par U4.
L'arrêt ne dépend donc pas d'une instruction de coupure exécutée par le STM32.
Le retour de WD_OK ne réarme pas tant qu'un nouveau front ARM n'est pas fourni.

Option W : timeout 4,5 ms minimum, 6,3 ms typique, 8,1 ms maximum aux conditions
de la fiche. Le budget d'arrêt après la dernière transition WD doit ajouter
la propagation de la logique et le délai réel jusqu'à extinction RF du Tomco.
Ces valeurs ne constituent pas une garantie de délai défaut logiciel -> RF
éteinte. Un défaut peut survenir entre deux validations ou laisser WD actif.

## Exigences de firmware à implémenter

- Produire WD uniquement après une validation centrale d'un cycle de surveillance
  complet : acquisitions nouvelles et valides, deux intégrateurs mis à jour,
  limites contrôlées, configuration cohérente, état d'émission cohérent.
- Chaque tâche critique doit publier une progression nouvelle, horodatée et
  consommée une seule fois par cette validation ; un ancien indicateur « OK »
  permanent ne suffit pas. Toute échéance manquée interdit le service WD.
- Ne pas confier WD à une sortie timer/PWM/DMA autonome, ni à une interruption
  périodique qui continuerait malgré l'arrêt de la surveillance principale.
- Un défaut détecté commande immédiatement Out=0, CONFIG_VALID=0 et ARM=0 ;
  mémoriser le défaut, interrompre le service WD et interdire le réarmement
  automatique, y compris après un redémarrage logiciel.
- Définir la politique de perte GUI/liaison. Si la session exige sa présence,
  utiliser une autorisation à durée limitée et un timeout distinct ; une liaison
  série active ne remplace pas la preuve de progression des tâches critiques.
- Au démarrage/reboot, garder les commandes d'autorisation basses. Exiger une
  nouvelle préparation et une demande explicite d'armement ; préserver une
  politique conservatrice pour les fenêtres d'énergie en cas d'historique perdu.
- Le watchdog interne peut compléter le diagnostic et le redémarrage, mais le
  watchdog externe doit rester relié directement à la coupure matérielle.

Une cadence nominale de validation de 1 ms est une hypothèse de départ,
pas une cadence implémentée ou qualifiée. Vérifier l'exécution au pire cas,
la gigue, les acquisitions et les interruptions avant de la retenir.

## Lacunes à fermer selon les exigences de risque

Le watchdog actuel détecte un manque de transitions ; ce n'est pas un watchdog
à fenêtre et il ne valide ni le contenu des calculs ni le bon séquencement des
tâches. Un bug qui poursuit les transitions WD peut rester invisible. Un
watchdog à fenêtre détecterait aussi des transitions trop précoces, mais ne
constituerait pas à lui seul une preuve de correction des deux intégrateurs.

Pour limiter indépendamment un tir dont Out serait bloqué à 1, prévoir une
limite matérielle de durée, avec conditions de déclenchement et de réarmement
qui ne puissent être prolongées indéfiniment par le même STM32. Une simple
temporisation retriggerable ou un timer MCU ne suffit pas à établir cette
indépendance. Durée maximale et énergie supplémentaire admissible restent à
définir avant dimensionnement ; aucun nouveau composant n'est choisi ici.

Si les limites d'énergie sur les deux fenêtres doivent rester assurées malgré
un STM32 qui calcule faux tout en restant actif, il faut une surveillance
indépendante de ces limites et analyser ses dépendances communes. Le chemin
rapide analogique existant protège l'amplitude ; il ne remplace pas ces limites.

L'entrée WDI de cette famille peut désactiver le watchdog lorsqu'elle flotte.
R3 existe, mais son efficacité doit être vérifiée en perte de liaison, MCU hors
tension, reset, configuration GPIO en entrée et avec les tolérances du composant.
Ne pas créditer le cas haute impédance comme couvert sans ce contrôle.

## Essais indispensables avant créditer cette fonction

Sur charge fictive, instrumenter WD, WD_OK, ARMED, GATE_OUT_MON et la RF réelle.
Injecter : blocage boucle principale ; tâche ADC ou intégration suspendue avec
interruptions toujours actives ; masque d'interruptions ; HardFault ; reset ;
MCU hors tension ; WD figé haut/bas puis haute impédance ; liaison interrompue ;
Out bloqué à 1 ; données périmées ou saturées ; progression WD persistante avec
surveillance arrêtée. Mesurer les délais et vérifier l'absence de réarmement.
Le dernier cas doit révéler la limite du watchdog simple, pas être déclaré
couvert par un essai où WD s'arrête seulement.

État : chemin matériel présent au schéma, logique statique testée ; application
STM32 complète absente. Aucune mesure physique de coupure sur défaut logiciel
n'est disponible. Pas de modification du schéma dans cette clarification.

Source : [ADM8316 et famille, Rev. D, tables 1/3, Watchdog Input et Watchdog
Software Considerations](https://www.analog.com/media/en/technical-documentation/data-sheets/ADM8316_8318_8319_8320_8321_8322.pdf).
