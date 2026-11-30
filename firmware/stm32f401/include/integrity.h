#ifndef FW_INTEGRITY_H
#define FW_INTEGRITY_H

#include <stdbool.h>
#include "safety_core.h"

/*
 * Controles d'integrite du coeur de securite.
 *
 * Trois protections independantes contre une alteration de la memoire (rayonnement,
 * defaut materiel, bogue ailleurs dans le programme) :
 *
 *   1. les INVARIANTS d'etat : relations qui doivent toujours etre vraies entre
 *      l'etat, les sorties et les defauts (par exemple « Out actif => etat FIRING ») ;
 *   2. le scellement des DONNEES CRITIQUES : apres une configuration acceptee, le CRC
 *      des limites et des seuils est memorise puis reverifie regulierement ;
 *   3. le CRC de la CALIBRATION, stockee en flash : calcule au demarrage, reverifie ensuite.
 *
 * Aucune de ces fonctions n'ecrit dans le materiel : elles renvoient un verdict, et
 * l'appelant leve le defaut F_INTEGRITY.
 */

/* Numero de l'invariant viole (0 = tous respectes). Sert au diagnostic. */
typedef enum {
    INV_OK = 0,
    INV_STATE_OUT_OF_RANGE,         /* l'etat n'est pas un etat connu                         */
    INV_OUT_WITHOUT_FIRING,         /* sortie Out active hors de l'etat FIRING                */
    INV_OUT_WITHOUT_CONFIGURATION,  /* sortie Out active sans configuration valide            */
    INV_CONFIG_VALID_WRONG_STATE,   /* CONFIG_VALID actif hors des etats qui l'autorisent     */
    INV_FAULT_STATE_NOT_SAFE,       /* etat FAULT avec une sortie active ou une configuration */
    INV_FAULT_WITHOUT_FLAGS,        /* etat FAULT sans aucun bit de defaut                    */
    INV_FLAGS_WITHOUT_FAULT_STATE,  /* bits de defaut presents hors de l'etat FAULT           */
    INV_HISTORY_INDEX,              /* indice de l'historique d'exposition hors du tableau    */
    INV_SHORT_WINDOW,               /* fenetre courte hors de 1 a 1000 ms                     */
    INV_DAC_BUSY_WRONG_STATE,       /* programmation du DAC en cours hors de PREPARING        */
    INV_LIMITS_INVALID              /* limites de puissance non finies ou non positives       */
} fw_invariant;

/* Verifie tous les invariants. Retourne INV_OK, ou le premier invariant viole. */
fw_invariant fw_check_invariants(const fw_core *core);

/* Memorise le CRC des donnees critiques. A appeler une fois la configuration acceptee. */
void fw_integrity_seal(fw_core *core);

/*
 * Recalcule le CRC des donnees critiques et le compare au CRC memorise.
 * Sans effet (retourne true) tant qu'aucune configuration n'est scellee.
 */
bool fw_integrity_verify_critical(const fw_core *core);

/* Memorise le CRC de la calibration. A appeler a l'initialisation. */
void fw_integrity_seal_calibration(fw_core *core);

/* Recalcule le CRC de la calibration et le compare a la valeur memorisee. */
bool fw_integrity_verify_calibration(const fw_core *core);

#endif
