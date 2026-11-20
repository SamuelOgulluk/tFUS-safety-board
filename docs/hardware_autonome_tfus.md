# Protections matérielles autonomes — recherche tFUS

**État actif après clarification du 23/10/2026 :** limites de durée et budgets de temps ON retirés. Protection instantanée J1/J2 conservée ; moyenne analogique de puissance ~10 s sur J1 seule (U59/U51, seuil U60 sur J16/1). Watchdog et verrouillages conservés. 298 composants. Voir [la description actuelle](puissance_moyenne_10s_20261023.md). Les mentions de temporisateurs/budgets ci-dessous décrivent l’état antérieur.

**Dernier schéma :** [version simplifiée](simplification_hardware_20261023.md),
306 composants, un watchdog et un DAC quatre voies. Cette note reste la source
des exemples tFUS ; aucune valeur électrique n'est un plafond clinique universel.

Recherche du 23 octobre 2026, pour compléter le hardware sans développer le
firmware STM32. **Mise à jour : les protections de secours sont maintenant
câblées au schéma**, avec budgets ON conservateurs et plafonds fixes ; voir
[l'implantation et ses limites](protections_autonomes_implantation.md).
La présente note conserve les sources et les propositions antérieures ; les
mentions « à ajouter / pas encore imposé » ci-dessous décrivent cet état antérieur.

## Conclusion de la recherche

Les sources examinées ne donnent pas un ensemble universel « puissance RF en W,
durée maximale d'impulsion, fenêtres 10/60 s » applicable à tout montage tFUS.
Elles permettent de définir des formes de signal pour qualifier l'électronique.
Les limites d'exposition nécessitent le lien mesuré/simulé entre RF électrique,
pression et échauffement dans le transducteur, le couplage, le crâne et les tissus.

Le consensus de reporting ne fixe pas de seuils de sécurité. Pour la moyenne
d'intensité, il demande d'expliciter l'intervalle choisi et indique que la durée
de pause à inclure dépend de la diffusion thermique, encore en recherche.
Une paire fixe 10 s / 60 s n'est donc pas justifiée comme exigence ITRUSST par
cette source. [Martin et al., reporting, §4.5](https://arxiv.org/html/2402.10027v1#S4.SS5).

## Protocoles humains documentés — exemples, pas plafonds universels

- **Fomenko et al., 2020** : 500 kHz ; PRF étudiées 200/500/1000 Hz ; à 1 kHz,
  DC 10/30/50 %, soit PD calculées de 100/300/500 µs ; sonications de 0,1 à
  0,5 s ; intervalle interstimulus de 5 s. Ne pas combiner sans précaution tous
  les maxima de sous-expériences distinctes.
  [Méthodes et résultats](https://elifesciences.org/articles/54497).
- **Legon et al., 2020** : 500 kHz ; PD 360 µs ; PRF 1 kHz ; DC 36 % ;
  train de 500 impulsions en 500 ms.
  [Méthodes](https://www.nature.com/articles/s41598-020-62265-8).
- **Sanguinetti et al., 2020** : 500 kHz ; PD 65 µs ; PRF annoncée 40 Hz ;
  DC annoncée 0,26 % ; durée de stimulation de 30 s dans l'expérience 1.
  Ce cas montre qu'un minimum de 100 µs ou un maximum de train de 500 ms serait
  une restriction de notre matériel/profil, pas une règle générale tFUS.
  La publication annonce aussi une période de 23 ms, incohérente avec 40 Hz
  (=25 ms) : ne pas recopier cette période pour dimensionner un circuit.
  [Focused Ultrasound Waveform](https://www.frontiersin.org/journals/human-neuroscience/articles/10.3389/fnhum.2020.00052/full).

## Repères de risque biophysique

Le résumé actuel d'ITRUSST indique notamment MI ou MI_tc ≤1,9 et plusieurs
critères thermiques alternatifs : température ≤39 °C ; doses thermiques selon
le tissu ; ou temps d'exposition selon TI. Les conditions du consensus complet
restent applicables. Ces repères ne sont pas des limites électriques aux ports
J1/J2. Les 10 s figurant dans la catégorie TI 5..6 sont une durée d'exposition
conditionnelle, pas une consigne de filtre RMS.
[Résumé officiel et lien vers le consensus 2025](https://itrusst.org/).

Le consensus final 2025 diffère de certains résumés du préprint de 2023,
notamment pour les doses thermiques par tissu. Éviter de figer des valeurs en
se fondant uniquement sur les anciens résumés.
[Référence de la publication finale](https://doi.org/10.1016/j.brs.2025.10.007).

## Profil de qualification proposé pour le premier prototype

**Choix d'ingénierie proposé, exclusivement pour les essais de caractérisation
sur charge fictive ; aucune validation d'exposition humaine.** Ce profil reprend
le domaine court déjà envisagé dans l'audit des filtres, en le rapprochant de
Fomenko/Legon. Il n'est pas encore imposé matériellement.

- Point de fonctionnement initial : porteuse 500 kHz.
- Impulsions de référence : 100, 300, 360 et 500 µs.
- PRF de référence : 1 kHz ; DC correspondants 10, 30, 36 et 50 %.
- Train de référence : jusqu'à 500 ms.
- Répétition de référence : période de 5 s, mesurée entre débuts de trains.
- Une fenêtre d'analyse à l'échelle de 500 ms et une à 5 s peuvent servir à
  tester la surveillance d'un train et de sa répétition. **Ce sont nos choix de
  banc**, pas deux limites thermiques validées ni une recommandation ITRUSST.
- Le filtrage RMS actuel doit être qualifié sur ces formes ; 65 µs reste hors
  du domaine initial de précision retenu dans le projet.
- Les seuils de déclenchement de durée doivent tenir compte des tolérances
  d'horloge/RC, du maintien RF_PRESENT et du délai jusqu'à extinction RF.
  Un train autorisé de 500 ms n'autorise pas une émission RF continue de 500 ms.

Il manque encore l'étalonnage électrique/acoustique et le modèle thermique pour
fixer Pmax, Emax et les deux fenêtres de protection définitives. Une sortie de
puissance de l'ampli de 100 W ou une limite constructeur de transducteur ne
constitue pas un plafond d'exposition. La voie réfléchie doit également être
dimensionnée selon la tenue ampli/coupleur/transducteur et la désadaptation,
sans attribuer à la littérature tFUS un taux de réflexion universel.

## Blocs matériels à ajouter au schéma

1. **Watchdog à fenêtre externe** : entrée et configuration maintenues dans un
   état surveillé même avec MCU absent/haute impédance ; limites de période
   fixées matériellement, sans accès MCU à une désactivation. Sortie directement
   dans les chemins de coupure et de mémorisation. Un TPS3430 constitue un
   candidat à étudier, pas un choix qualifié ; ses broches SET permettent aussi
   une désactivation, qu'il faut donc empêcher par le câblage.
   [Fiche TI](https://www.ti.com/lit/ds/symlink/tps3430.pdf).
2. **Limite d'impulsion RF continue** : base de temps externe au STM32,
   déclenchement sur RF réelle et/ou commande selon analyse des cas de panne,
   accumulation indépendante de la commande MCU. Les trous RF brefs et les
   fronts répétés ne doivent pas prolonger indéfiniment le budget.
3. **Limite de train/répétition et de temps ON cumulé** : distingue l'impulsion
   élémentaire du train ; impose un repos ou un budget de répétition. Le STM32
   ne peut pas effacer les compteurs par un simple nouveau ARM/Out. Une limite
   d'impulsion seule laisserait passer une suite illimitée d'impulsions valides.
4. **Surveillance autonome de puissance/énergie** : si les deux limites doivent
   rester assurées quand le STM32 calcule faux, il faut traiter une grandeur
   proportionnelle à la puissance et comparer à des limites indépendantes. Deux
   RC sur VRMS ne suffisent pas : VRMS est une amplitude et les RC réalisent des
   moyennes exponentielles, pas des fenêtres rectangulaires glissantes. Option
   analogique : enveloppes conservatrices démontrées, mise au carré/mesure de
   puissance, intégration, comparateurs. Option exacte : acquisition et logique
   dédiée indépendante (CPLD/FPGA, avec mémoire/horloge suffisantes), à concevoir
   et vérifier. Cette seconde option comporte une conception logique, même sans
   firmware STM32. Un budget ON avec plafond de puissance fixe peut être une
   protection conservatrice plus simple, après preuve de la borne d'énergie.
5. **Plafonds physiques et verrouillage de configuration** : le STM32 ne doit
   pouvoir ni relever les plafonds absolus ni les neutraliser. Les DAC existants
   sont programmables par lui : ils ne suffisent donc pas comme seule limite
   indépendante. Références, plage des seuils et états au démarrage doivent
   également être supervisés.
6. **Mémoire de défaut indépendante du réarmement logiciel** : défaut prioritaire,
   acquittement physique requis après faute, retour d'alimentation inhibé et
   aucune séquence GPIO capable de lever seule ce verrou. U25 garde son utilité,
   mais son ARM actuel vient du STM32 ; le simple besoin d'un nouveau front
   n'empêche pas un firmware défaillant de le reproduire.

Tous les défauts doivent retirer l'autorisation GATE et déclencher le verrou
matériel ; conserver SHUTDOWN comme inhibition complémentaire avec son délai
propre. Vérifier l'état du PTT réel du Tomco : sa combinaison OU avec GATE ne
doit pas permettre de contourner le blank. L'indépendance du STM32 ne suffit
pas à établir une tolérance à toute panne des détecteurs ou de l'amplificateur.

## État

Les voies rapides J1/J2, U25 et le watchdog simple sont présents. Les six points
ci-dessus définissent les compléments et renforcements nécessaires ; ils ne
sont pas prétendus implémentés. Aucun seuil clinique en W/J ni délai garanti
de coupure n'est déduit des seuls articles. Le PCB reste à compléter et à
qualifier après conception de ces blocs.
