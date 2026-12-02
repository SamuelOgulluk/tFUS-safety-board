/*
 * Controles d'integrite du coeur de securite (invariants + scellement CRC32).
 *
 * Voir `integrity.h` pour le detail des trois protections independantes.
 */

#include "integrity.h"

#include <stddef.h>
#include "crc32.h"
#include "fw_math.h"
#include "fw_memory.h"

/* ============================================================================
 * 1. Constantes de controle IEEE-754 et bornes d'invariants
 * ============================================================================ */

#define IEEE754_SIGN_MASK       0x80000000u /* Bit de signe d'un float binary32 */
#define SHORT_WINDOW_MIN_MS     1u
#define SHORT_WINDOW_MAX_MS     1000u

/* ============================================================================
 * 2. Fonctions auxiliaires
 * ============================================================================ */

/* Retourne vrai si `x` est fini et strictement positif (independant des options -ffast-math). */
static bool is_finite_positive(float x)
{
    union {
        float f;
        uint32_t u;
    } bits = { x };

    const bool finite   = (bits.u & FW_IEEE754_EXP_MASK) != FW_IEEE754_EXP_MASK;
    const bool positive = ((bits.u & IEEE754_SIGN_MASK) == 0u) && (x > 0.0f);
    return finite && positive;
}

/* Etats dans lesquels `CONFIG_VALID` est autorise a etre actif. */
static bool state_allows_config_valid(fw_state state)
{
    return (state == FW_WAIT_ACK) || (state == FW_READY) || (state == FW_FIRING);
}

/* Verifie que toutes les limites de puissance actives sont finies et > 0. */
static bool limits_are_valid(const fw_core *core)
{
    return is_finite_positive(core->output.peak_w[0])
        && is_finite_positive(core->output.peak_w[1])
        && is_finite_positive(core->output.short_limit_w)
        && is_finite_positive(core->output.long_limit_w);
}

/* ============================================================================
 * 3. Invariants d'etat
 * ============================================================================ */

fw_invariant fw_check_invariants(const fw_core *core)
{
    const bool out          = core->output.out;
    const bool config_valid = core->output.config_valid;

    if (core->state > FW_FAULT) {
        return INV_STATE_OUT_OF_RANGE;
    }

    /* Regle fondamentale : la sortie Out n'est autorisee que pendant un tir valide. */
    if (out && core->state != FW_FIRING) {
        return INV_OUT_WITHOUT_FIRING;
    }
    if (out && !core->configured) {
        return INV_OUT_WITHOUT_CONFIGURATION;
    }
    if (config_valid && !(core->configured && state_allows_config_valid(core->state))) {
        return INV_CONFIG_VALID_WRONG_STATE;
    }

    /* L'etat FAULT impose des sorties coupees, aucune config active et au moins un bit de defaut. */
    if (core->state == FW_FAULT) {
        if (out || config_valid || core->configured) {
            return INV_FAULT_STATE_NOT_SAFE;
        }
        if (core->faults == 0u) {
            return INV_FAULT_WITHOUT_FLAGS;
        }
    } else if (core->faults != 0u) {
        return INV_FLAGS_WITHOUT_FAULT_STATE;
    }

    if (core->history_index >= FW_HISTORY_MS) {
        return INV_HISTORY_INDEX;
    }
    if (core->short_window_ms < SHORT_WINDOW_MIN_MS
        || core->short_window_ms > SHORT_WINDOW_MAX_MS) {
        return INV_SHORT_WINDOW;
    }
    if (core->dac_busy && core->state != FW_PREPARING) {
        return INV_DAC_BUSY_WRONG_STATE;
    }
    if (core->configured && !limits_are_valid(core)) {
        return INV_LIMITS_INVALID;
    }

    return INV_OK;
}

/* ============================================================================
 * 4. Scellement CRC32 des donnees critiques en RAM
 * ============================================================================ */

/*
 * Instantane deterministe des donnees immuables tant que la configuration est
 * active (exclut les sorties et mesures qui varient a chaque milliseconde).
 */
typedef struct {
    fw_config configuration; /* Consigne recue du PC                           */
    uint32_t  digest;        /* Empreinte CRC32 de la commande CMD_CONFIG      */
    uint32_t  short_window_ms;
    uint8_t   ranges;        /* Gammes de mesure selectionnees                 */
    uint8_t   padding[3];    /* Rembourrage explicite toujours a zero          */
    uint16_t  dac[4];        /* Codes DAC80504 programmes                      */
    float     threshold_v[4];/* Tensions de seuil correspondantes [V]          */
    float     peak_w[2];     /* Plafonds de puissance crete [W]                */
    float     short_limit_w; /* Plafond moyenne courte [W]                     */
    float     long_limit_w;  /* Plafond moyenne longue 10 s [W]                */
} critical_data;

static uint32_t compute_critical_crc(const fw_core *core)
{
    critical_data data;

    /* Mise a zero complete pour garantir le determinisme des octets de rembourrage. */
    memset(&data, 0, sizeof(data));

    data.configuration   = core->cfg;
    data.digest          = core->config_digest;
    data.short_window_ms = core->short_window_ms;
    data.ranges          = core->output.ranges;
    data.short_limit_w   = core->output.short_limit_w;
    data.long_limit_w    = core->output.long_limit_w;

    for (unsigned i = 0u; i < 4u; i++) {
        data.dac[i]         = core->output.dac[i];
        data.threshold_v[i] = core->output.threshold_v[i];
    }
    for (unsigned i = 0u; i < 2u; i++) {
        data.peak_w[i] = core->output.peak_w[i];
    }

    return fw_crc32((const uint8_t *)&data, sizeof(data));
}

void fw_integrity_seal(fw_core *core)
{
    core->crit_crc    = compute_critical_crc(core);
    core->crit_sealed = true;
}

bool fw_integrity_verify_critical(const fw_core *core)
{
    if (!core->crit_sealed || !core->configured) {
        return true;
    }
    return compute_critical_crc(core) == core->crit_crc;
}

/* ============================================================================
 * 5. Verification CRC32 de la calibration en flash
 * ============================================================================ */

static uint32_t compute_calibration_crc(const fw_core *core)
{
    return fw_crc32((const uint8_t *)core->cal, sizeof(*core->cal));
}

void fw_integrity_seal_calibration(fw_core *core)
{
    core->cal_crc = compute_calibration_crc(core);
}

bool fw_integrity_verify_calibration(const fw_core *core)
{
    return compute_calibration_crc(core) == core->cal_crc;
}
