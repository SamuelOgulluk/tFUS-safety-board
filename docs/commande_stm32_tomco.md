# Commande STM32 / ampli — 30 octobre 2026

Voir [l’architecture active](architecture_stm32_average_20261030.md) pour les conditions exactes de configuration, de CLEAR_N et de Blanking.

Les seules limites matérielles de puissance sont maintenant les limites RF instantanées J1/J2. Les moyennes de puissance doivent être calculées par le futur firmware à partir des RMS calibrés, puis provoquer Out bas sur dépassement. Aucun firmware n’est encore implémenté. Une activité watchdog valide n’atteste pas de la bonne exécution de ce calcul.

Les modifications de seuil RF désarment toujours U58. Le réarmement reste physique par SW2, au repos. J16/1 est non connecté ; RESERVED_RESET ne réarme pas. Les mesures RMS directes et les huit voies ADC sont conservées.
