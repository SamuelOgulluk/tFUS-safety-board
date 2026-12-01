# LTspice : cohérence des filtres à 517 kHz, tirs minimaux de 50 µs

## Conclusion limitée au modèle

Les 12 essais ont terminé dans LTspice. Avec le modèle idéal décrit ci-dessous, les valeurs actuelles permettent une lecture approchant le régime établi dans les 5 dernières microsecondes d’un tir de 50 µs. Ce résultat ne constitue pas une précision garantie du composant réel.

Sur le tir nominal, la moyenne de la mesure analogique à l’entrée de l’ADC, ramenée en volts RMS RF par une calibration continue simulée, vaut 0.319809 V, contre 0.321081 V RMS pour le signal réel au nœud RFIN du modèle, soit -0.396 %. Cette erreur est celle du modèle, pas celle de l’ADL5511 réel.

Une intégration de la mesure RMS calibrée au carré limitée strictement aux 50 µs ne récupère que 80.57 % de l’énergie du tir simulé. En prolongeant jusqu’à 250 µs après le tir, elle récupère 99.88 %. Cette récupération presque complète vient essentiellement de la conservation d’aire du filtre idéal ; elle ne valide pas l’énergie mesurée par le circuit réel.

Les quatre phases testées donnent une erreur de fin de tir allant de -0.396 à -0.096 %. Le balayage commun ±5 % des capacités donne environ −0,335 à −0,468 %. Ce ne sont pas des bornes de précision : les erreurs de gain, offset, température, non-linéarité et filtres internes restent hors modèle. Le passage du pas maximal 10 ns à 5 ns change l’erreur de fin de tir de 0.00170 point de pourcentage.

## Circuit et hypothèses

Les valeurs sont vérifiées contre l’export du schéma actif : R6=75 Ω, C18=100 nF, R1=10 kΩ, R8=20 kΩ, C3=100 pF, R40=100 Ω, C66=1 nF, branche RF rapide 8,87 kΩ/2,2 kΩ et C40=100 nF. L’alimentation et les tampons sont supposés idéaux et déjà établis.

Le générateur possède 50 Ω de résistance source et représente 0,30 V RMS incident équivalent chargé par 50 Ω, correspondant nominalement à 30 V RMS sur la ligne avant un couplage de 40 dB. Les 75 Ω en parallèle avec le détecteur modélisé par 250 Ω et la branche rapide produisent environ 0,321 V RMS au détecteur. Cette différence est un effet de charge dans le modèle, pas une erreur RMS.

Le filtre RMS est représenté par carré du signal RF, 400 Ω et 22 nF + 20 pF, puis racine carrée. Le gain illustratif 1,9 et l’offset illustratif 23 mV ne sont pas des paramètres étalonnés à 517 kHz. Le gain de lecture est corrigé par comparaison à une simulation continue de 1 ms, sur les 50 dernières périodes entières ; le zéro est soustrait avant la mise au carré des lectures. L’ADC n’est pas numérisé : seuls son signal analogique d’entrée et les RC qui le précèdent sont modélisés.

FLT1 (10 kΩ, 1 nF + 5 pF), FLT2 (400 Ω, 4,7 nF + 0,4 pF) et FLT3 (250 Ω, 8,2 nF + 0,8 pF) sont représentés comme branches de diagnostic séparées, avec buffers de détection idéaux. Ils ne sont pas artificiellement mis en cascade dans la voie RMS. Leur interaction complète avec l’algorithme interne du composant n’est donc pas validée. La page fabricant consultée propose des S-paramètres mais aucun macromodèle transitoire ADL5511 exploitable n’a été identifié.

Les essais incluent 10, 50, 100, 200 et 1000 µs ; quatre phases pour 50 µs ; deux variations communes des capacités ; un pas deux fois plus fin et un train 50 µs ON / 50 µs OFF. Pour le train, on compare l’énergie sur une période entière : compter une « queue » isolée inclurait les tirs suivants et serait erroné.

## Conséquences pour le futur firmware

Une lecture d’amplitude pendant le tir devrait être synchronisée vers sa fin ; le modèle ne vérifie pas que le balayage de huit canaux de l’ADC atteint cette fenêtre de 5 µs. Pour les moyennes de puissance, éviter de tronquer arbitrairement les lectures à l’arrêt RF : traiter aussi la décroissance ou caractériser une correction. La calibration et la caractérisation des tirs sur le composant réel restent indispensables. Aucune modification de condensateur, de schéma, de PCB ou de firmware n’est faite.

## Reproduire

Ouvrir hardware/simulation/ltspice/adl5511_517k_50us/essai_517k_50us.asc dans LTspice puis Run. Trois panneaux sont prévus : RF à RFIN, RMS idéale filtrée et tension analogique à l’entrée ADC. Le fichier pulse_50us.inc contient tout le montage de l’essai et doit rester dans le même dossier. Les 12 fichiers .net sont aussi exécutables individuellement. Les scripts hardware/tools/build_adl_517k_50us.py, run_adl_517k_50us.py et analyze_adl_517k_50us.py permettent de reproduire les calculs ; le schéma natif est conservé.

Sources : [ADL5511, description et équations des filtres](https://www.analog.com/media/en/technical-documentation/data-sheets/adl5511.pdf), [ressources fabricant](https://www.analog.com/en/products/adl5511.html). Les anciennes simulations de carte complète restent historiques et ne sont pas réutilisées pour conclure ici.
