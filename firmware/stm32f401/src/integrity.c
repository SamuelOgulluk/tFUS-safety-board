#include "integrity.h"
#include "crc32.h"
#include "fw_memory.h"

#include <stddef.h>

/* ------------------------------------------------------------------------ */
/* Aide : un nombre flottant est-il fini et strictement positif ?            */
/* ------------------------------------------------------------------------ */

/*
 * Un flottant IEEE-754 est « fini » quand ses bits d'exposant ne sont pas tous
 * a 1 (sinon c'est l'infini ou « pas un nombre »). Les bits sont lus par une
 * union pour ne pas dependre des options de calcul flottant du compilateur.
 */
static bool is_finite_positive(float x)
{
    union { float f; uint32_t u; } v = { x };
    bool finite   = (v.u & 0x7F800000u) != 0x7F800000u;
    bool positive = (v.u & 0x80000000u) == 0 && x > 0.0f;

    return finite && positive;
}

/* ------------------------------------------------------------------------ */
/* 1. Invariants d'etat                                                      */
/* ------------------------------------------------------------------------ */

/* Etats dans lesquels CONFIG_VALID peut etre actif : ATTENTE_ACQUITTEMENT, PRET, TIR. */
static bool state_allows_config_valid(fw_state state)
{
    return state == FW_WAIT_ACK || state == FW_READY || state == FW_FIRING;
}

/* Les limites de puissance n'ont de sens que si une configuration est active. */
static bool limits_are_valid(const fw_core *core)
{
    return is_finite_positive(core->output.peak_w[0])
        && is_finite_positive(core->output.peak_w[1])
        && is_finite_positive(core->output.short_limit_w)
        && is_finite_positive(core->output.long_limit_w);
}

fw_invariant fw_check_invariants(const fw_core *core)
{
    const bool out          = core->output.out;
    const bool config_valid = core->output.config_valid;

    if (core->state > FW_FAULT) {
        return INV_STATE_OUT_OF_RANGE;
    }

    /* Regle fondamentale : la sortie qui autorise la RF n'existe que pendant un tir. */
    if (out && core->state != FW_FIRING) {
        return INV_OUT_WITHOUT_FIRING;
    }
    if (out && !core->configured) {
        return INV_OUT_WITHOUT_CONFIGURATION;
    }
    if (config_valid && !(core->configured && state_allows_config_valid(core->state))) {
        return INV_CONFIG_VALID_WRONG_STATE;
    }

    /* L'etat de defaut est un etat sur : rien d'actif, et au moins un bit de defaut. */
    if (core->state == FW_FAULT) {
        if (out || config_valid || core->configured) {
            return INV_FAULT_STATE_NOT_SAFE;
        }
        if (core->faults == 0) {
            return INV_FAULT_WITHOUT_FLAGS;
        }
    } else if (core->faults != 0) {
        return INV_FLAGS_WITHOUT_FAULT_STATE;
    }

    if (core->history_index >= FW_HISTORY_MS) {
        return INV_HISTORY_INDEX;
    }
    if (core->short_window_ms < 1 || core->short_window_ms > 1000) {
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

/* ------------------------------------------------------------------------ */
/* 2. Scellement des donnees critiques                                       */
/* ------------------------------------------------------------------------ */

/*
 * Copie des donnees qui ne changent plus tant que la configuration est active.
 * Les champs qui varient (sortie Out, historique, mesures) en sont exclus, sinon
 * le CRC changerait a chaque milliseconde.
 */
typedef struct {
    fw_config configuration;    /* ce que le PC a demande                      */
    uint32_t  digest;           /* identifiant de la configuration             */
    uint32_t  short_window_ms;
    uint8_t   ranges;           /* gammes de mesure choisies                   */
    uint8_t   padding[3];       /* remplissage explicite, toujours a zero      */
    uint16_t  dac[4];           /* codes des seuils                            */
    float     threshold_v[4];   /* tensions de seuil correspondantes           */
    float     peak_w[2];        /* plafonds de puissance instantanee           */
    float     short_limit_w;
    float     long_limit_w;
} critical_data;

static uint32_t critical_crc(const fw_core *core)
{
    critical_data data;

    /* Mise a zero complete : les octets de remplissage doivent etre deterministes. */
    memset(&data, 0, sizeof(data));

    data.configuration   = core->cfg;
    data.digest          = core->config_digest;
    data.short_window_ms = core->short_window_ms;
    data.ranges          = core->output.ranges;
    data.short_limit_w   = core->output.short_limit_w;
    data.long_limit_w    = core->output.long_limit_w;
    for (unsigned i = 0; i < 4; i++) {
        data.dac[i]         = core->output.dac[i];
        data.threshold_v[i] = core->output.threshold_v[i];
    }
    for (unsigned i = 0; i < 2; i++) {
        data.peak_w[i] = core->output.peak_w[i];
    }

    return fw_crc32((const uint8_t *)&data, sizeof(data));
}

void fw_integrity_seal(fw_core *core)
{
    core->crit_crc    = critical_crc(core);
    core->crit_sealed = true;
}

bool fw_integrity_verify_critical(const fw_core *core)
{
    /* Seule une configuration acceptee est scellee ; sinon il n'y a rien a verifier. */
    if (!core->crit_sealed || !core->configured) {
        return true;
    }
    return critical_crc(core) == core->crit_crc;
}

/* ------------------------------------------------------------------------ */
/* 3. CRC de la calibration (en flash)                                       */
/* ------------------------------------------------------------------------ */

static uint32_t calibration_crc(const fw_core *core)
{
    return fw_crc32((const uint8_t *)core->cal, sizeof(*core->cal));
}

void fw_integrity_seal_calibration(fw_core *core)
{
    core->cal_crc = calibration_crc(core);
}

bool fw_integrity_verify_calibration(const fw_core *core)
{
    return calibration_crc(core) == core->cal_crc;
}
