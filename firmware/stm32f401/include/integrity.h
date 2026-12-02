/*
 * Controles d'integrite du coeur de securite.
 *
 * Trois protections independantes contre une alteration memoire (rayonnement,
 * defaut materiel, bogue dans un autre module) :
 *   1. Invariants d'etat : relations toujours vraies entre etat, sorties et defauts.
 *   2. Scellement des donnees critiques : CRC32 des limites et seuils actifs en RAM.
 *   3. CRC32 de la calibration en flash : calcule au demarrage, reverifie ensuite.
 *
 * Aucune fonction de ce module ne touche au materiel : elles rendent un verdict,
 * et l'appelant verrouille le defaut `F_INTEGRITY`.
 */

#ifndef FW_INTEGRITY_H
#define FW_INTEGRITY_H

#include <stdbool.h>
#include "safety_core.h"

/* ============================================================================
 * 1. Codes de diagnostic des invariants
 * ============================================================================ */

typedef enum {
    INV_OK = 0,
    INV_STATE_OUT_OF_RANGE,        /* L'etat courant n'est pas une valeur connue              */
    INV_OUT_WITHOUT_FIRING,        /* Sortie Out active hors de l'etat FW_FIRING              */
    INV_OUT_WITHOUT_CONFIGURATION, /* Sortie Out active sans configuration valide             */
    INV_CONFIG_VALID_WRONG_STATE,  /* CONFIG_VALID actif hors WAIT_ACK / READY / FIRING       */
    INV_FAULT_STATE_NOT_SAFE,      /* Etat FW_FAULT avec une sortie ou configuration active   */
    INV_FAULT_WITHOUT_FLAGS,       /* Etat FW_FAULT sans aucun bit de defaut positionne       */
    INV_FLAGS_WITHOUT_FAULT_STATE, /* Bits de defaut non nuls hors de l'etat FW_FAULT         */
    INV_HISTORY_INDEX,             /* Indice circulaire d'historique >= FW_HISTORY_MS         */
    INV_SHORT_WINDOW,              /* Fenetre courte hors [1 ms, 1000 ms]                     */
    INV_DAC_BUSY_WRONG_STATE,      /* Programmation DAC en cours hors de FW_PREPARING         */
    INV_LIMITS_INVALID             /* Limites de puissance non finies ou <= 0                 */
} fw_invariant;

/* ============================================================================
 * 2. Interface publique
 * ============================================================================ */

/* Verifie tous les invariants d'etat ; retourne INV_OK ou le premier viole. */
fw_invariant fw_check_invariants(const fw_core *core);

/* Calcule et memorise le CRC32 des limites/seuils de la configuration active. */
void fw_integrity_seal(fw_core *core);

/* Recalcule le CRC32 critique et le compare au sceau (vrai si non scelle). */
bool fw_integrity_verify_critical(const fw_core *core);

/* Calcule et memorise le CRC32 de la structure de calibration en flash. */
void fw_integrity_seal_calibration(fw_core *core);

/* Recalcule le CRC32 de la calibration et le compare a la valeur memorisee. */
bool fw_integrity_verify_calibration(const fw_core *core);

#endif /* FW_INTEGRITY_H */
