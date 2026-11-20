> Document historique du 30 octobre. Les trois alimentations signalées ci-dessous sont corrigées depuis le 2 novembre : voir [le bilan actuel](firmware_compatibilite_hardware_20261102.md).

# Compatibilité firmware et matériel — 30 octobre 2026

Le firmware est dans [firmware/stm32f401](../firmware/stm32f401/README.md). Cette tâche n’a modifié aucun schéma ni PCB. Les résultats détaillés sont dans `firmware/stm32f401/build/hardware_audit.json`, `resource_summary.json` et `verification.json`.

Les 24 signaux de J5 ont été comparés à la netlist actuelle. Les affectations MCU reprennent les contacts Nucleo prévus : PA0/PA1 pour les mesures, SPI2 sur PB13/14/15, commandes et retours de gamme sur PA4/PB0 et PC1/PC0, captures GATE sur PB8/PB9, retours OV/ARMED sur PC2/PC3. Aucun conflit de GPIO ou de périphérique n’a été identifié. Le support Nucleo historique J14/J15 n’est pas dans la hiérarchie active : câbler la Nucleo suivant J5 et `pinmap.csv`, et vérifier le faisceau réel.

ADC1 à 20 MHz réalise les deux conversions avec 28 cycles d’acquisition plus 12 cycles de conversion par voie : budget nominal d’environ 4 µs dans un créneau de 5 µs, soit 200 000 paires/s. La présence du DMA et de la FPU évite d’avoir à accélérer le MCP3208 pour suivre les tirs de 50 µs. Le MCP3208 reste à une cadence de diagnostic, une voie par milliseconde, sans mobiliser tout le bus pendant un scan complet.

La base de temps utilise le MCO 8 MHz existant du ST-LINK en HSE bypass, avec cœur à 80 MHz. La source est exigée et surveillée par CSS ; pas de repli automatique sur un RC non qualifié. Vérifier la révision et les ponts de la Nucleo suivant UM1724 §7.9.1. TIM2 déclenche l’ADC ; TIM4 capture GATE_IN/GATE_OUT ; TIM5 fournit le temps en microsecondes et l’échéance de tir. USART2 via ST-LINK est disponible pour la GUI ; une image USART1 correspond à TX/RX de J5. Les fronts du watchdog externe viennent de la boucle de contrôle. L’IWDG interne est distinct. Aucun timer périodique autonome ne maintient WD après un blocage de la boucle.

Les images finales occupent environ 22 ko de flash et 42 ko de RAM statique. Le lien réserve 8 ko pour la pile et laisse environ 47 ko supplémentaires libres dans les 96 ko du F401RE. Les vecteurs Reset, DMA, ADC, captures, échéance et UART ont été vérifiés dans les ELF compilés. La calibration est stockée dans la flash du MCU ; aucun EEPROM ni RAM externe n’est nécessaire pour les fonctions présentes.

La vérification de la netlist confirme que le DAC utilise sa référence interne. La référence U38 pour le biais est différente. Les registres SPI sont programmés et relus selon la fiche, puis les quatre seuils sont contrôlés par l’ADC externe. Un bit ACT confirme l’état logique mémorisé, pas le gain analogique réel : l’injection RF reste nécessaire pour qualifier les gammes et détecter leurs défaillances analogiques.

## Points qui empêchent une promesse de fabrication sans réserve

Trois anomalies ERC préexistantes restent : VDD, broche 5, de U63, U64 et U65 n’est pas alimenté dans le schéma actuel. Ces broches sont rattachées à leurs découplages, sans rail. Il faut corriger leurs raccordements selon les fiches et recontrôler les surveillances avant fabrication. Ce sont des connexions à résoudre, pas un problème de manque de broches du STM32.

Les coefficients réels et leurs incertitudes ne sont pas disponibles. La version de production refuse donc le profil synthétique. Le marquage « qualifié » d’un profil est une déclaration de l’équipe après mesures et revue, pas une certification obtenue par le logiciel.

La fréquence réelle de l’AWG et la forme d’onde ne sont pas mesurées par cette version du firmware. La conversion MI/ISppa/ISpta exige que le signal, le transducteur et les conditions correspondent au domaine de calibration. Une mesure de puissance électrique ne remplace pas le champ acoustique, l’échauffement crânien ou les autres risques du système.

Les captures et l’acquisition doivent être mesurées sur cible, ainsi que le temps entre défaut et extinction RF. La réserve du budget d’énergie doit couvrir le plus mauvais arrêt, y compris une boucle MCU figée. Elle peut rendre certains protocoles incompatibles avec le délai de secours existant : il faut vérifier ce point avec les coefficients réels avant de figer le PCB.

La puissance à faible niveau et les faibles réflexions restent limitées par le plancher des détecteurs et la directivité du coupleur. Le budget conservateur utilise aussi le plafond matériel et le temps GATE, mais ne couvre pas à lui seul une rupture commune du prélèvement RF ou un défaut analogique qui supprimerait la protection instantanée.

Enfin, les alimentations partielles, les courants de retour et la dissipation du régulateur doivent être qualifiés sur l’implantation réelle. Le firmware peut vérifier les ressources et plusieurs incohérences ; il ne démontre pas ces comportements avant fabrication.

## Sources primaires

- [STM32F401RE, fiche ST](https://www.st.com/resource/en/datasheet/stm32f401re.pdf).
- [RM0368, manuel de référence ST](https://www.st.com/resource/en/reference_manual/rm0368-stm32f401xbc-and-stm32f401xde-advanced-armbased-32bit-mcus-stmicroelectronics.pdf).
- [UM1724, Nucleo MB1136](https://www.st.com/resource/en/user_manual/um1724-stm32-nucleo64-boards-mb1136-stmicroelectronics.pdf).
- [DAC80504, fiche TI](https://www.ti.com/lit/ds/symlink/dac80504.pdf).
- [TPS3430, fiche TI](https://www.ti.com/lit/ds/symlink/tps3430.pdf).
- [MCP3208, Microchip](https://www.microchip.com/en-us/product/MCP3208).
- [ADL5511, Analog Devices](https://www.analog.com/media/en/technical-documentation/data-sheets/adl5511.pdf).

Aucun manque de ressource MCU ni ajout de composant pour ces fonctions logicielles n’a été identifié. Ce résultat ne permet pas d’affirmer qu’aucune correction matérielle ne sera nécessaire après les essais.
