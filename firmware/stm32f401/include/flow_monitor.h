/*
 * Surveillance du deroulement du programme (« program flow monitoring »).
 *
 * Un watchdog classique prouve seulement que la boucle principale tourne : une
 * boucle qui sauterait une etape (lecture de l'ADC, controle des entrees...) le
 * satisferait quand meme. Ici, chaque etape obligatoire laisse un « point de
 * passage » ; le watchdog externe n'est servi que si TOUS les points ont ete
 * franchis depuis la derniere echeance.
 *
 * Utilisation :
 *   flow_checkpoint(&flow, STAGE_X);    dans chaque etape, a chaque passage
 *   flow_period_complete(&flow);        a chaque echeance du watchdog
 */

#ifndef FW_FLOW_MONITOR_H
#define FW_FLOW_MONITOR_H

#include <stdbool.h>
#include <stdint.h>

/* ============================================================================
 * 1. Structure d'etat
 * ============================================================================ */

typedef struct {
    uint32_t required; /* Masque des points de passage obligatoires       */
    uint32_t seen;     /* Points franchis depuis la derniere echeance     */
} flow_monitor;

/* ============================================================================
 * 2. Interface publique
 * ============================================================================ */

/* Declare les points de passage obligatoires (un bit par etape). */
void flow_init(flow_monitor *flow, uint32_t required_mask);

/* Enregistre le passage par une etape de la boucle principale. */
void flow_checkpoint(flow_monitor *flow, uint32_t stage_bit);

/*
 * Cloture la periode : retourne vrai si toutes les etapes obligatoires ont ete
 * franchies, puis remet `seen` a zero pour la periode suivante.
 */
bool flow_period_complete(flow_monitor *flow);

/* Retourne le masque des etapes manquantes sur la periode en cours. */
uint32_t flow_missing(const flow_monitor *flow);

#endif /* FW_FLOW_MONITOR_H */
