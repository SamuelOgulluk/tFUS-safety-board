# Mesures RMS : équations à reprendre dans le futur firmware STM32

Date : 30 octobre 2026. Note de conception, pas une calibration validée ni du firmware implémenté.

## Trajet et définitions

J1 → C18 → U8 ADL5511 → VRMS_J1_RAW → R1/R8 et C3 → Analog1 → U29A → ADC MCP3208 CH0 et copie Analog1_MCU (J5/2).

J10 expose VRMS_J1_RAW et GND pour le contrôle en haute impédance. Il ne faut pas utiliser une terminaison d’oscilloscope de 50 Ω sur cette sortie.

- `v_J1(t)` : tension instantanée réellement présente sur le port J1, pas sur la ligne de puissance avant le coupleur.
- `V_J1_RMS` : amplitude RMS du signal sur J1 pendant l’intervalle de mesure défini.
- `V_RAW` : tension de la sortie VRMS de U8, déjà traitée et filtrée dans le détecteur, avant le pont externe.
- `V_Analog1` : tension conditionnée du même détecteur ; ce n’est pas directement une puissance en watts.

La voie J2 est symétrique : U9, C20, R2/R9, C4, Analog2, U29B, MCP3208 CH1 et Analog2_MCU (J5/4). Chaque voie doit avoir ses propres coefficients.

## Transfert stabilisé

Le pont vaut nominalement :

\[
\alpha=\frac{R8}{R1+R8}=\frac{20\,k\Omega}{10\,k\Omega+20\,k\Omega}=\frac23
\]

En régime établi et en négligeant la petite atténuation du couplage C18 :

\[
V_{RAW}\simeq K_{RMS}V_{J1,RMS}+V_{offset}
\]

\[
\boxed{V_{Analog1}\simeq\frac23\left(K_{RMS}V_{J1,RMS}+V_{offset}\right)}
\]

`K_RMS` est le gain effectif mesuré dans les conditions d’utilisation ; `V_offset` est l’interception du transfert correspondant. Ils incluent les effets de charge retenus lors de la calibration et ne doivent pas être remplacés par des constantes typiques de fiche technique.

Pour un sinus `v_J1(t) = A sin(2πft)`, avec `A` en volts crête :

\[
V_{J1,RMS}=\frac{A}{\sqrt2},\qquad
V_{Analog1}\simeq\frac23\left(K_{RMS}\frac{A}{\sqrt2}+V_{offset}\right)
\]

Cette relation suppose une amplitude stabilisée et une RMS calculée sur un intervalle adapté. Pour un tir tronqué sur un nombre non entier de périodes, la RMS exacte sur le tir peut dépendre de la phase.

### Exemple illustratif non utilisable comme calibration

Le modèle réduit de simulation utilise `K_RMS = 1,9` et `V_offset = 23 mV`, d’où :

\[
V_{Analog1}\simeq 1{,}267\,V_{J1,RMS}+15{,}3\,mV
\]

Ces chiffres ne sont pas des coefficients validés à 517 kHz. Ne pas les inscrire comme calibration de production dans le firmware.

## Filtre externe Analog1

Entre la tension réellement présente sur VRMS_J1_RAW et Analog1, avec une charge de tampon supposée négligeable :

\[
\tau_A=(R1\parallel R8)C3\simeq6{,}667\,k\Omega\times100\,pF=0{,}667\,\mu s
\]

\[
\boxed{V_{Analog1}(s)=\frac{2/3}{1+s\tau_A}V_{RAW}(s)}
\]

La coupure nominale est d’environ 239 kHz. Il s’agit du petit filtrage externe ; il ne représente ni la réponse complète du détecteur ni une moyenne de puissance sur 10 s.

En aval, R40 = 100 Ω et C66 = 1 nF ajoutent un RC nominal de 100 ns à l’entrée CH0. Les offsets du tampon, le temps d’acquisition et le multiplexage du MCP3208 doivent être intégrés à la calibration et au calendrier d’échantillonnage. La copie vers l’ADC interne du STM32 constitue un autre chemin à calibrer si elle est utilisée.

## Conversion à prévoir côté firmware

Pour le MCP3208 12 bits, de code `N` entre 0 et 4095 :

\[
V_{ADC}\simeq \frac{N}{4096}V_{REF}
\]

`V_REF` vaut nominalement 3 V, mais sa valeur réelle et l’erreur ADC doivent être prises en compte. L’expression ci-dessus est une approximation de conversion, pas un modèle exact des transitions et de la quantification.

En supposant le tampon à gain unité et la mesure stabilisée :

\[
V_{J1,RMS}\simeq\frac{\tfrac32 V_{Analog1}-V_{offset}}{K_{RMS}}
\]

Pour l’implémentation, privilégier des coefficients de calibration de chaîne complète, par voie et fréquence utile :

\[
V_{ADC}=a_{cal}\,V_{J1,RMS}+b_{cal},\qquad
\boxed{V_{J1,RMS}\simeq\frac{V_{ADC}-b_{cal}}{a_{cal}}}
\]

Cette calibration peut intégrer le pont, le tampon, le couplage, le détecteur et l’acquisition. Si les coefficients sont établis directement à partir des codes ADC, ne pas appliquer une seconde fois le rapport 2/3 ou la conversion en tension déjà absorbée par ces coefficients. Leur plage de validité, le bruit à zéro et les mesures hors plage doivent être caractérisés ; une mesure incohérente ne doit pas être interprétée automatiquement comme une absence de puissance.

La puissance doit être déduite d’une calibration de la chaîne coupleur/atténuateurs/charge. `P = V_RMS² / 50 Ω` ne s’applique directement qu’à une tension réellement mesurée sur une charge résistive de 50 Ω. L’entrée de la carte n’est pas une résistance parfaite de 50 Ω. La puissance moyenne doit être calculée à partir d’une grandeur proportionnelle à `V_RMS²`, pas en moyennant seulement `V_RMS`.

## Cas discuté : 517 kHz, tir minimal de 50 µs

Les valeurs actuelles sont C19 = 1 nF (FLT1), C26 = 4,7 nF (FLT2), C24 = 8,2 nF (FLT3), C22 = 22 nF (FLT4). Pour FLT4, le RC interne nominal utilisé dans le modèle est 400 Ω × (22 nF + 20 pF), soit 8,808 µs.

La relation stabilisée ne décrit pas toute la montée/descente d’un tir. La sortie dépend du passé du signal. Le modèle réduit carré/RC/racine testé dans LTspice présente environ −0,4 % d’écart sur une lecture moyennée pendant les 5 dernières microsecondes d’un tir nominal de 50 µs, après calibration continue simulée. Ce résultat n’est pas une précision garantie de l’ADL5511 : l’interaction complète de FLT1/2/3 avec son algorithme et l’échantillonnage réel ne sont pas validés.

Dans le même modèle, intégrer la mesure calibrée au carré uniquement pendant les 50 µs récupère environ 80,6 % de l’énergie. Le futur traitement doit donc considérer la décroissance après le tir, une mesure continue ou une correction caractérisée. La fenêtre de lecture en fin de tir doit être compatible avec la cadence réelle et le balayage des voies ADC ; la simulation analogique ne le démontre pas.

## Références du projet

- [Acquisition et affectation des huit voies](monitoring_adc.md).
- [Architecture active](architecture_stm32_average_20261030.md).
- [Rapport LTspice et limites du modèle](../output/adl5511_517k_50us/RAPPORT.md).
- [Valeurs normalisées des résistances](resistances_normalisees_20261030.md).
- [ADL5511 : fiche fabricant](https://www.analog.com/media/en/technical-documentation/data-sheets/adl5511.pdf).

À établir avant usage : coefficients mesurés par voie et fréquence, plage d’amplitude valide, réponse aux tirs réels, calendrier ADC et conversion finale en watts. Aucun firmware, schéma ou PCB n’est modifié par cette note.
