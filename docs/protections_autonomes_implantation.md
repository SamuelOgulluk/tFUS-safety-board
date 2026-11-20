# Protections autonomes — révision du 30 octobre 2026

Voir [l’architecture active](architecture_stm32_average_20261030.md). La protection moyenne autonome et la surveillance de NEG12 sont supprimées. Le matériel conserve la coupure RF instantanée des deux voies, le watchdog à fenêtre, les surveillances d’alimentation/référence, la demande d’arrêt SW1, le contact J17 et le verrou à réarmement physique au repos.

La moyenne de puissance dépend du futur firmware STM32 et n’est pas encore implémentée. Le watchdog ne garantit pas son calcul correct. Il n’y a pas de limite matérielle de durée de tir. Le contrôle du projet actif conserve 62 anomalies préexistantes : ne pas assimiler cette modification à une validation médicale ou de fabrication.
