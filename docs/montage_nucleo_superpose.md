# Nucleo-F401RE superposée — 20 octobre 2026

Ajout effectué dans le projet **live** `board_safety`, feuille 8 « SUPPORT NUCLEO F401RE » et PCB du même nom. La Nucleo complète, ST-LINK conservé, s'enfiche au-dessus de la carte SAR.

- **J14 et J15** : deux supports femelles traversants **2 × 19, pas 2,54 mm**, pour CN7 et CN10. Empreinte standard KiCad `Connector_PinSocket_2.54mm:PinSocket_2x19_P2.54mm_Vertical`.
- **H1, H2, H3** : trois trous non métallisés Ø2,2 mm pour vis et entretoises **M2 isolantes**, diamètre extérieur conseillé ≤4 mm. Leur position reprend les trois fixations du plan ST. La hauteur de **12 mm** du modèle est illustrative : choisir la référence des supports puis confirmer l'engagement des broches et la hauteur réelle des entretoises avant fabrication.
- Nucleo **70 × 82,5 mm**, USB vers le bord supérieur. Écartement entre les centres des deux supports : **60,96 mm** ; entre les rangées extérieures : **63,50 mm**. Origine Nucleo sur notre PCB : X=45, Y=45 mm. Les positions de J14/J15 et H1–H3 sont verrouillées ensemble dans cette proposition.
- **J5** devient un accès de service optionnel, DNP et exclu de la nomenclature. Son ancienne empreinte à huit pastilles a été corrigée pour correspondre à ses 32 broches.

## Connexions et alimentation

Les signaux existants du STM32 sont repris sur les supports ; aucun changement de GPIO n'est requis. Le fichier [support_nucleo_brochage.csv](support_nucleo_brochage.csv) donne la correspondance complète des 76 contacts.

Attention à la numérotation physique : l'empreinte femelle standard est numérotée depuis sa face d'accouplement. Vue de dessus sur notre PCB, sa pastille 1 est à droite de la pastille 2. Pour conserver CN7/CN10 dans le sens du plan ST, **pastille 1 du support = broche 2 Nucleo**, pastille 2 = broche 1, puis inversion de chaque paire. Cette correspondance est appliquée au schéma et vérifiée sur les coordonnées des 76 pastilles.

Le +5 V SAR arrive uniquement sur **CN7/6 E5V**. Configurer **JP5 sur E5V (2–3)** et retirer JP1 conformément au manuel ST ; vérifier le courant disponible et la dissipation du régulateur SAR avant alimentation. Le 3,3 V local de la SAR n'est pas relié à la sortie 3,3 V Nucleo ; CN7/5 VDD, CN7/16 3V3, CN7/18 5V et CN7/24 VIN restent non connectées côté support. Les masses sont communes.

## Implantation et vue 3D

Le contour porteur **120 × 100 mm** est une proposition mécanique, pas un PCB prêt à fabriquer. Les empreintes déjà importées ont conservé leur placement (sauf correction de J5) ; le placement final et le routage restent à effectuer. Dégager les trois fixations, les supports et l'accès USB. Sous la Nucleo, vérifier la hauteur des composants et l'isolation ; les connecteurs hauts devront être placés hors de son emprise.

La [vue 3D](../outputs/nucleo_mount/vue_3d_nucleo.png) montre les supports et une **enveloppe simplifiée** de la Nucleo, pas un modèle détaillé officiel. Les modèles d'encombrement sont enregistrés dans `board_safety/3d` et attachés aux empreintes ; aucune bibliothèque supplémentaire à installer. Dans KiCad PCB, utiliser **Alt+3** pour ouvrir le visualiseur 3D.

Vérifications : 601 connexions préexistantes conservées ; 76 contacts des supports contrôlés ; mêmes 12 anomalies ERC qu'avant l'ajout (8 erreurs et 4 avertissements), aucune nouvelle. PCB sans pistes routées. La validation mécanique finale reste à faire avec les références de connecteurs et la carte Nucleo réellement achetées.

Sources : [carte NUCLEO-F401RE et photo ST](https://www.st.com/en/evaluation-tools/nucleo-f401re.html), [manuel officiel UM1724](https://www.st.com/resource/en/user_manual/um1724-stm32-nucleo64-boards-mb1136-stmicroelectronics.pdf), figure 5 pour la mécanique et tableau des connecteurs Morpho pour le F401RE.

## J1 et J2 en SMA de bord de carte — 6 novembre 2026 (remplace la note sur la surélévation)

**Décision finale :** J1 et J2 passent de SMA verticaux, sous la Nucleo, à des **SMA de bord de carte** sur le bord gauche. Le câble se branche par le côté, hors de l'emprise de la Nucleo : **il n'est pas nécessaire de surélever la Nucleo**. Les supports J14 et J15 et les entretoises H1 à H3 ne changent pas.

Le changement est fait dans la copie `hv_copie_20261106` (pas dans `board_safety/`) : empreinte `Connector_Coaxial:SMA_Amphenol_132289_EdgeMount`, pistes RF de 48 mm (J1) et 51 mm (J2) vers les détecteurs. Détails et vérifications dans `hv_copie_20261106/CORRECTIONS_HV.md`. À confirmer avant commande : l'épaisseur de carte du connecteur et sa référence exacte.

Remarque : dans la copie, J10 et J11 (embases 1×2 de test) ont été déplacés plus loin pour sortir de la Nucleo.
