# Essai : J6, J7, J22, J24 en BNC horizontaux sur le bord de carte (23 novembre 2026)

Essai fait sur une **copie** de la carte ; le projet n'a pas ete modifie (sauvegarde : depot git).

- Empreinte : TE Connectivity 1478035 (BNC coude 50 ohms, 4 pattes de blindage), Connector_Coaxial:BNC_TEConnectivity_1478035_Horizontal. Broches a 9 mm du bord ; le canon depasse de 8,4 mm.
- Positions : J6 (x 173,2), J7 (x 201,3), J22 (x 219,5) sur le bord nord ; J24 (y 124) sur le bord ouest.
- Les nouveaux pads traversants (4 pattes de blindage + broche centrale) tombent sur des canaux de bus : 21 pistes et 1 via en conflit (Blanking, V_OV_LO, V_OV_HI, GATE_IN_MON, TXgateIn, TXgateOut, SPI2_MOSI, PA_PWR_REQ, GAIN_J2_REQ, MRI_GND).
- Reroutage automatique (8 directions, pistes de 0,3 a 0,5 mm) : 19 liaisons sur 25 refaites, 6 non refaites (Blanking x4, SPI2_MOSI x2). DRC : 11 erreurs (zone J24) et 6 liaisons non connectees, micro-segments. Non applique.
- Pour J24, trois des quatre pattes de blindage deviennent des pastilles sans numero (la masse isolee MRI_GND n'a pas de plan) : un seul fil relie le blindage.
