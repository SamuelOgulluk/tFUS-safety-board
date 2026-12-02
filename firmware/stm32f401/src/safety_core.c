/*
 * Coeur de securite deterministe (calculs acoustiques, dose, seuils, defauts).
 *
 * Ce module implemente toutes les decisions de securite independamment du
 * materiel STM32 :
 *   1. Validation du profil de calibration en flash.
 *   2. Conversion des plafonds FDA (MI, ISPPA, ISPTA) en plafonds de puissance
 *      electrique et en codes DAC80504 pour les comparateurs analogiques rapides.
 *   3. Conversion des echantillons ADC rapide (ADL5511) en puissance RF
 *      conservative et integration energetique sur fenetres glissantes (courte
 *      et longue 10 s).
 *   4. Surveillance des alimentations (MCP3208 + ADC1 interne avec VREFINT) et
 *      autodiagnostic croise des deux chaines de detection RF.
 *   5. Machine a etats (BOOT -> SAFE -> PREPARING -> WAIT_ACK -> READY -> FIRING)
 *      avec verifications d'integrite et arret d'urgence deterministe.
 *
 * Regle d'or : tous les arrondis et marges sont orientes du cote conservateur
 * (plafond arrondi par defaut, energie/dose arrondie par exces).
 */

#include "safety_core.h"

#include <stddef.h>
#include "fw_math.h"
#include "fw_memory.h"
#include "integrity.h"

/* ============================================================================
 * 1. Constantes physiques, materielles et temporelles
 * ============================================================================ */

/* Conversions d'unites */
#define US_PER_MS                    1000u
#define US_PER_MS_F                  1000.0f
#define US_PER_SECOND_F              1000000.0f /* 1 s = 1e6 us ; 1 J = 1e6 uJ ; 1 MHz = 1e6 Hz */
#define MV_PER_VOLT                  1000.0f
#define HISTORY_DURATION_US_F        ((float)FW_HISTORY_MS * US_PER_MS_F) /* 10 s = 1e7 us */
#define SAMPLE_PERIOD_S              ((float)FW_SAMPLE_US * 1e-6f)        /* 5 us = 5e-6 s */

/* Dimensions materielles de la carte de securite */
#define RF_CHANNEL_COUNT             2u    /* 0 = incidente (FWD), 1 = reflechie (REF)     */
#define RF_RANGE_COUNT               2u    /* 0 = gamme normale, 1 = gamme sensible        */
#define DAC_CHANNEL_COUNT            4u    /* FWD_HI, FWD_LO, REF_HI, REF_LO               */
#define MONITOR_CHANNEL_COUNT        8u    /* 8 voies de l'ADC externe MCP3208             */
#define RAIL_CHANNEL_COUNT           4u    /* 12 V, 6,5 V, 5 V, 3,3 V mesures par le MCU   */

/* Indices des voies du MCP3208 (ADC externe de surveillance) */
#define MONITOR_CH_DAC_FIRST         2u    /* CH2..CH5 : relecture des 4 seuils DAC        */
#define MONITOR_CH_RAIL_5V           6u    /* CH6 : rail 5 V via pont diviseur 1/2         */
#define MONITOR_CH_RAIL_3V3          7u    /* CH7 : rail 3,3 V via pont diviseur 1/2       */
#define MONITOR_RAIL_DIVIDER_INV     2.0f  /* Pont 10 kOhm / 10 kOhm -> facteur x2         */

/* Quantifications ADC (12 bits) et DAC (16 bits) */
#define ADC_12BIT_MAX_CODE           4095u
#define ADC_12BIT_FULL_SCALE_F       4095.0f  /* Borne haute conservative pour k_mv        */
#define ADC_12BIT_LEVELS_F           4096.0f  /* Pas de quantification 2^12                */
#define ADC_SATURATION_CODE          4090u    /* Proche pleine echelle -> F_ADC_OVERRUN    */
#define DAC_16BIT_LEVELS_F           65536.0f /* Pas de quantification 2^16 (DAC80504)     */
#define DAC_16BIT_MAX_CODE_F         65535.0f

/* Bornes de validation d'un profil de calibration en flash */
#define CAL_FREQ_MIN_HZ              200000u  /* 200 kHz : borne basse bande tFUS          */
#define CAL_FREQ_MAX_HZ              2000000u /* 2 MHz   : borne haute bande tFUS          */
#define CAL_MAX_POWER_CEILING_W      100.0f   /* Plafond absolu de la carte de securite    */
#define CAL_RMS_POWER_GUARD_MIN      1.0f     /* Facteur multiplicatif conservatif >= 1    */
#define CAL_VDDA_UPPER_MIN_MV        3300.0f  /* Plage admissible pour la borne haute VDDA */
#define CAL_VDDA_UPPER_MAX_MV        3600.0f
#define CAL_ADC_REF_MIN_MV           2900.0f  /* Reference 3,0 V du MCP3208 (+/- 100 mV)   */
#define CAL_ADC_REF_MAX_MV           3100.0f
#define CAL_TIME_GUARD_MIN           1.0f     /* Multiplicateur conservatif temps de gate  */
#define CAL_TIME_GUARD_MAX           1.2f
#define CAL_RESPONSE_GUARD_MIN_US    13000u   /* Latence min d'arret materiel (13 ms)      */
#define CAL_RESPONSE_GUARD_MAX_US    100000u  /* Borne haute de vraisemblance (100 ms)     */
#define CAL_CAPTURE_EDGE_GUARD_MAX_US 100u    /* Marge max par front de gate (100 us)      */

/* Bornes de validation d'une commande CMD_CONFIG */
#define CFG_DURATION_MIN_US          50u         /* Tir le plus court : 50 us              */
#define CFG_DURATION_MAX_US          1800000000u /* Tir le plus long  : 30 min (1800 s)    */
#define CFG_SHORT_WINDOW_MIN_MS      1u          /* Fenetre moyenne courte : 1 ms .. 1 s   */
#define CFG_SHORT_WINDOW_MAX_MS      1000u
#define CFG_DEFAULT_SHORT_WINDOW_MS  100u        /* Valeur initiale au demarrage (100 ms)  */
#define CFG_HOST_TIMEOUT_MIN_MS      50u         /* Timeout heartbeat PC : 50 .. 250 ms    */
#define CFG_HOST_TIMEOUT_MAX_MS      250u

/* Comptabilisation d'exposition et garde-fous numeriques */
#define BOOT_BIN_WORST_CASE_UJ       100000u       /* 100 W x 1 ms : pire cas pre-demarrage */
#define MAX_PLAUSIBLE_POWER_W        10000.0f      /* > 10 kW = anomalie -> F_INTERNAL      */
#define MAX_BIN_ENERGY_UJ            4000000000.0f /* Garde anti-debordement uint32_t       */
#define MAX_GATE_ON_PER_TICK_US      1500u         /* Temps max plausible de gate / tick    */
#define MAX_GATE_EDGES_PER_TICK      1000u         /* Nombre max plausible de fronts / tick */
#define MAX_GUARDED_GATE_US          ((float)MAX_GATE_ON_PER_TICK_US * CAL_TIME_GUARD_MAX) /* 1800 us */

/* Temporisations de sequence, fraicheur et stabilisation */
#define QUIET_HISTORY_UNCERTAIN_US   10000000u /* 10 s de silence si historique incertain  */
#define QUIET_NORMAL_US              20000u    /* 20 ms de silence avant CONFIG normal     */
#define DAC_PROGRAMMING_TIMEOUT_US   20000u    /* 20 ms max pour les 21 trames SPI du DAC  */
#define DAC_SETTLE_BEFORE_READBACK_US 20000u   /* 20 ms apres LDAC avant relecture MCP3208 */
#define PREPARE_SETTLE_US            30000u    /* 30 ms + 2 trames propres -> CONFIG_VALID */
#define DAC_READBACK_MIN_GOOD_FRAMES 2u
#define RANGE_ACK_SETTLE_US          2000u     /* 2 ms de stabilisation relais / ARMED     */
#define ADC_FAST_STALE_US            1500u     /* 1,5 ms max sans bloc DMA ADC rapide      */
#define ADC_MONITOR_STALE_US         30000u    /* 30 ms max sans serie MCP3208 (configure) */

/* Surveillance des alimentations : fenetres MCP3208 [mV] et MCU [V] */
#define MCP_RAIL_5V_MIN_MV           4750.0f
#define MCP_RAIL_5V_MAX_MV           5250.0f
#define MCP_RAIL_3V3_MIN_MV          3000.0f
#define MCP_RAIL_3V3_MAX_MV          3550.0f

#define STM32_VREFINT_CAL_V          3.3f      /* Tension de calibration usine VREFINT     */
#define RAIL_VDDA_MIN_V              3.0f      /* Fenetre valide alimentation Nucleo VDDA  */
#define RAIL_VDDA_MAX_V              3.6f
#define RAIL_XCHECK_5V_TOL_V         0.35f     /* Ecart max MCU vs MCP3208 sur 5 V (diag)  */
#define RAIL_XCHECK_3V3_TOL_V        0.25f     /* Ecart max MCU vs MCP3208 sur 3,3 V       */
#define RAIL_FAULT_MASK              (FW_RAIL_12V | FW_RAIL_6V5 | FW_RAIL_5V | FW_RAIL_3V3 | FW_RAIL_VDDA)
#define RAIL_STRIKES_TO_FAULT        2u        /* 2 mesures consecutives hors fenetre      */

/* Autodiagnostic croise des deux chaines de detection RF */
#define QUIET_POWER_FLOOR_FACTOR     4.0f      /* Seuil de silence : max(4 * floor, 0,1 W) */
#define QUIET_POWER_MIN_W            0.1f
#define DET_OFFSET_CHECK_MIN_MV      5.0f      /* Controle « bloque bas » si offset > 5 mV */
#define DET_STUCK_LOW_RATIO          0.5f      /* Bloque bas si tension < 50 % de l'offset */
#define DET_BLIND_MIN_GATE_US        900u      /* Gate quasi continue (>= 900 us sur 1 ms) */
#define DET_BLIND_PEAK_RATIO         0.5f      /* Energie RMS > 50 % de peak_w * gate_us   */
#define DET_STUCK_STRIKES_TO_FAULT   5u        /* 5 ticks consecutifs -> bloque haut/bas   */
#define DET_BLIND_STRIKES_TO_FAULT   3u        /* 3 ticks consecutifs -> voie rapide KO    */
#define STRIKE_COUNTER_MAX           255u

/* Masques d'entrees et de defauts regroupes */
#define INPUTS_RF_OR_GATE            (I_RF_PRESENT | I_GATE_IN | I_GATE_OUT)
#define INPUTS_UNSAFE_FOR_IDLE       (I_RF_PRESENT | I_GATE_IN | I_GATE_OUT | I_OV)
#define FAULTS_INVALIDATING_HISTORY  (F_ADC_OVERRUN | F_ADC_STALE | F_CAPTURE | F_TIMING \
                                    | F_INTERNAL | F_STACK | F_INTEGRITY | F_FLOW | F_RESET)

/*
 * Rapports de division des ponts resistifs (R198-R205) et fenetres admissibles
 * des 4 rails mesures par l'ADC1 du MCU (ordre : 12 V, 6,5 V, 5 V, 3,3 V) :
 *   - 12 V  : 10 kOhm / (47 kOhm + 10 kOhm)
 *   - 6,5 V : 10 kOhm / (22 kOhm + 10 kOhm)
 *   - 5 V   : 10 kOhm / (10 kOhm + 10 kOhm)
 *   - 3,3 V : 10 kOhm / (10 kOhm + 10 kOhm)
 *             MIC5239-3.3 : 3,23..3,37 V sur plage thermique + 2 % ; OVLO eFuse >= 3,54 V.
 */
static const float RAIL_DIVIDER_RATIO[RAIL_CHANNEL_COUNT] = {
    10.0f / 57.0f,
    10.0f / 32.0f,
    0.5f,
    0.5f
};

static const float RAIL_MIN_V[RAIL_CHANNEL_COUNT] = { 9.0f,  6.0f, 4.75f, 3.0f  };
static const float RAIL_MAX_V[RAIL_CHANNEL_COUNT] = { 14.5f, 7.0f, 5.25f, 3.55f };

/* ============================================================================
 * 2. Fonctions auxiliaires internes (arithmetique, sorties, bornes)
 * ============================================================================ */

static float max_f(float a, float b)
{
    return (a > b) ? a : b;
}

static bool is_positive(float x)
{
    return isfinite(x) && (x > 0.0f);
}

static bool is_non_negative(float x)
{
    return isfinite(x) && (x >= 0.0f);
}

/* Difference de temps modulo 2^32 (insensible au debordement de TIM5 a ~71 min). */
static uint32_t elapsed_us(uint32_t now_us, uint32_t then_us)
{
    return now_us - then_us;
}

/* Incremente un compteur de strikes uint8_t avec saturation a 255. */
static uint8_t saturate_inc(uint8_t value)
{
    return (value < STRIKE_COUNTER_MAX) ? (uint8_t)(value + 1u) : STRIKE_COUNTER_MAX;
}

/* Extrait le masque de gammes constatees sur les retours relais (bit0=J1, bit1=J2). */
static uint8_t decode_range_inputs(uint32_t input_bits)
{
    uint8_t actual = 0u;

    if (input_bits & I_RANGE1) {
        actual |= 1u;
    }
    if (input_bits & I_RANGE2) {
        actual |= 2u;
    }
    return actual;
}

/* Met a jour l'image interne des sorties et commande immediatement le materiel. */
static void drive_outputs(fw_core *core, bool out, bool config_valid)
{
    core->output.out          = out;
    core->output.config_valid = config_valid;
    core->io.set_outputs(core->io.user, out, config_valid);
}

/*
 * Verifie que les fenetres energetiques (10 s et fenetre courte) disposent
 * d'une marge suffisante, y compris l'energie qui serait encore emise pendant
 * `response_guard_us` en cas de perte totale du logiciel.
 */
static bool exposure_windows_ok(const fw_core *core, float short_limit_w,
                                float long_limit_w, float peak_w)
{
    const float response_guard_uj = peak_w * (float)core->cal->response_guard_us;
    const float long_guard_uj     = (long_limit_w < peak_w) ? response_guard_uj : 0.0f;
    const float short_guard_uj    = (short_limit_w < peak_w) ? response_guard_uj : 0.0f;

    const float long_budget_uj  = long_limit_w * HISTORY_DURATION_US_F;
    const float short_budget_uj = short_limit_w * (float)core->short_window_ms * US_PER_MS_F;

    if (long_budget_uj < (float)core->long_uj + long_guard_uj) {
        return false;
    }
    if (short_budget_uj < (float)core->short_uj + short_guard_uj) {
        return false;
    }
    return true;
}

/*
 * Calcule la gamme de gain et les codes DAC80504 (seuil haut et seuil bas)
 * pour une voie RF (`channel` = 0 incidente, 1 reflechie) et une limite `limit_w`.
 *
 * Strategie :
 *   - Essaie la gamme sensible (`g = 1`) en premier (meilleure precision), puis
 *     bascule sur la gamme normale (`g = 0`) si le seuil sort de la plage du DAC.
 *   - Arrondi conservateur vers un declenchement plus precoce :
 *       seuil haut arrondi par defaut (floor), seuil bas arrondi par exces (ceil).
 */
static bool compute_channel_thresholds(const fw_calibration *cal, unsigned channel,
                                       float limit_w, fw_outputs *out)
{
    for (unsigned attempt = 0u; attempt < RF_RANGE_COUNT; attempt++) {
        const unsigned range = 1u - attempt;

        /* Amplitude minimale attendue sur la voie rapide a la limite `limit_w`. */
        const float amplitude_v = (cal->fast_min_v_sqrtw[channel][range] * sqrtf(limit_w))
                                - cal->fast_error_v[channel];
        if (!is_positive(amplitude_v)) {
            continue;
        }

        /* Tensions cibles symetriques autour de VBIAS_RF puis ramenées a la sortie DAC. */
        const float target_hi_v = cal->bias_v + amplitude_v;
        const float target_lo_v = cal->bias_v - amplitude_v;
        const float dac_hi_v    = (target_hi_v - cal->hi_offset_v) / cal->threshold_slope;
        const float dac_lo_v    = (target_lo_v - cal->lo_offset_v) / cal->threshold_slope;

        if (dac_hi_v < 0.0f || dac_hi_v > cal->dac_fs_v
            || dac_lo_v < 0.0f || dac_lo_v > cal->dac_fs_v) {
            continue;
        }

        /* Conversion en codes 16 bits DAC80504 avec arrondi conservateur. */
        const float code_hi_f = (dac_hi_v / cal->dac_fs_v) * DAC_16BIT_LEVELS_F;
        const float code_lo_f = (dac_lo_v / cal->dac_fs_v) * DAC_16BIT_LEVELS_F;
        if (code_hi_f >= DAC_16BIT_LEVELS_F || code_lo_f > DAC_16BIT_MAX_CODE_F) {
            continue;
        }

        uint16_t code_hi = (uint16_t)code_hi_f; /* Troncature = arrondi vers le bas  */
        uint16_t code_lo = (uint16_t)code_lo_f;
        if ((float)code_lo < code_lo_f) {
            code_lo++;                          /* Arrondi vers le haut (seuil bas)  */
        }

        const unsigned idx_hi = channel * 2u;
        const unsigned idx_lo = idx_hi + 1u;

        out->dac[idx_hi] = code_hi;
        out->dac[idx_lo] = code_lo;

        /* Tensions exactes produites apres quantification (reference pour relecture MCP3208). */
        out->threshold_v[idx_hi] = cal->hi_offset_v
                                 + (cal->threshold_slope * cal->dac_fs_v * (float)code_hi / DAC_16BIT_LEVELS_F);
        out->threshold_v[idx_lo] = cal->lo_offset_v
                                 + (cal->threshold_slope * cal->dac_fs_v * (float)code_lo / DAC_16BIT_LEVELS_F);

        if (range != 0u) {
            out->ranges |= (uint8_t)(1u << channel);
        }
        return true;
    }

    return false;
}

/* Valide tous les champs scalaires d'une demande CMD_CONFIG contre la calibration. */
static bool config_parameters_valid(const fw_calibration *cal, const fw_config *cfg)
{
    if (cfg->profile_id != cal->id || cfg->frequency_hz != cal->frequency_hz) {
        return false;
    }
    if (cfg->duration_us < CFG_DURATION_MIN_US || cfg->duration_us > CFG_DURATION_MAX_US) {
        return false;
    }
    if (cfg->short_window_ms < CFG_SHORT_WINDOW_MIN_MS
        || cfg->short_window_ms > CFG_SHORT_WINDOW_MAX_MS) {
        return false;
    }
    if (cfg->host_timeout_ms < CFG_HOST_TIMEOUT_MIN_MS
        || cfg->host_timeout_ms > CFG_HOST_TIMEOUT_MAX_MS) {
        return false;
    }
    if (!is_positive(cfg->forward_peak_w) || !is_positive(cfg->reflected_peak_w)
        || !is_positive(cfg->short_average_w) || !is_positive(cfg->long_average_w)
        || !is_positive(cfg->mi_max) || !is_positive(cfg->isppa_max)
        || !is_positive(cfg->ispta_max)) {
        return false;
    }
    if (cfg->forward_peak_w > cal->maximum_power_w
        || cfg->reflected_peak_w > cal->maximum_power_w
        || cfg->mi_max > cal->mi_limit
        || cfg->isppa_max > cal->isppa_limit
        || cfg->ispta_max > cal->ispta_limit) {
        return false;
    }
    return true;
}

/*
 * Autodiagnostic croise des deux chemins de mesure RF (sans circuit d'injection) :
 *   1. En etat READY au repos (aucune gate ni RF_PRESENT) : un ADL5511 au-dessus
 *      du plancher de bruit (bloque haut) ou sous la moitie de son offset nul
 *      (bloque bas / sortie a la masse) est en defaut apres 5 ticks consecutifs.
 *   2. En tir avec une gate quasi continue (>= 900 us) : si la voie RMS mesure
 *      une puissance significative (> 50 % du plafond crete et > 1 W) alors que
 *      RF_PRESENT reste bas, la chaine rapide OPA810/comparateur est aveugle
 *      (defaut apres 3 ticks consecutifs).
 */
static bool check_detector_health(fw_core *core, float measured_uj, uint32_t gate_on_us)
{
    if (!core->profile_valid || !core->sampled) {
        return true;
    }

    const bool ready_and_quiet = (core->state == FW_READY)
                              && ((core->inputs & INPUTS_RF_OR_GATE) == 0u);
    const float quiet_power_ceiling_w = max_f(core->cal->rms_floor_w * QUIET_POWER_FLOOR_FACTOR,
                                              QUIET_POWER_MIN_W);
    bool stuck_hi = false;
    bool stuck_lo = false;

    for (unsigned ch = 0u; ch < RF_CHANNEL_COUNT; ch++) {
        const float zero_offset_mv = core->cal->rms_b_mv[ch];

        if (core->measured_w[ch] > quiet_power_ceiling_w) {
            stuck_hi = true;
        }
        if (zero_offset_mv > DET_OFFSET_CHECK_MIN_MV
            && core->raw_mv[ch] < (DET_STUCK_LOW_RATIO * zero_offset_mv)) {
            stuck_lo = true;
        }
    }

    core->det_hi = (ready_and_quiet && stuck_hi) ? saturate_inc(core->det_hi) : 0u;
    core->det_lo = (ready_and_quiet && stuck_lo) ? saturate_inc(core->det_lo) : 0u;

    /* Presence RF vue par la voie RMS (> 50 % du plafond et > 1 W pendant gate_on_us). */
    const bool rms_sees_rf = (measured_uj > (DET_BLIND_PEAK_RATIO * core->output.peak_w[0] * (float)gate_on_us))
                          && (measured_uj > (float)gate_on_us);
    const bool fast_path_blind = (core->state == FW_FIRING)
                              && (gate_on_us >= DET_BLIND_MIN_GATE_US)
                              && rms_sees_rf
                              && ((core->inputs & I_RF_PRESENT) == 0u);

    core->det_blind = fast_path_blind ? saturate_inc(core->det_blind) : 0u;

    if (core->det_hi >= DET_STUCK_STRIKES_TO_FAULT
        || core->det_lo >= DET_STUCK_STRIKES_TO_FAULT
        || core->det_blind >= DET_BLIND_STRIKES_TO_FAULT) {
        core->sampled = false;
        fw_fault(core, F_DETECTOR);
        return false;
    }

    return true;
}

/* ============================================================================
 * 3. Validation du profil de calibration et initialisation
 * ============================================================================ */

bool fw_profile_usable(const fw_core *core)
{
    const fw_calibration *cal = core->cal;

    if (cal == NULL) {
        return false;
    }

    /* Profil qualifie, ou profil de banc explicitement autorise par le build --bench. */
    const bool qualified_ok = (cal->flags & FW_CAL_QUALIFIED) != 0u;
    const bool bench_ok     = ((cal->flags & FW_CAL_BENCH) != 0u) && core->allow_bench;
    if (!qualified_ok && !bench_ok) {
        return false;
    }

    /* Frequence et plafond de puissance electrique de la carte */
    if (cal->frequency_hz < CAL_FREQ_MIN_HZ || cal->frequency_hz > CAL_FREQ_MAX_HZ
        || !is_positive(cal->maximum_power_w)
        || cal->maximum_power_w > CAL_MAX_POWER_CEILING_W) {
        return false;
    }

    /* Chaine RMS, tensions de reference ADC/VDDA */
    if (!is_positive(cal->rms_power_guard) || cal->rms_power_guard < CAL_RMS_POWER_GUARD_MIN
        || !is_non_negative(cal->rms_floor_w)
        || !is_positive(cal->mcu_vdda_upper_mv)
        || cal->mcu_vdda_upper_mv < CAL_VDDA_UPPER_MIN_MV
        || cal->mcu_vdda_upper_mv > CAL_VDDA_UPPER_MAX_MV
        || !is_positive(cal->adc_ref_mv)
        || cal->adc_ref_mv < CAL_ADC_REF_MIN_MV
        || cal->adc_ref_mv > CAL_ADC_REF_MAX_MV) {
        return false;
    }

    /* Facteurs acoustiques, plafonds FDA, etage DAC et marges temporelles */
    if (!is_positive(cal->pressure_squared_mpa2_per_w)
        || !is_positive(cal->intensity_wcm2_per_w)
        || !is_positive(cal->mi_limit)
        || !is_positive(cal->isppa_limit)
        || !is_positive(cal->ispta_limit)
        || !is_positive(cal->threshold_slope)
        || !is_positive(cal->dac_fs_v)
        || !is_positive(cal->readback_tolerance_mv)
        || !is_positive(cal->time_guard)
        || cal->time_guard < CAL_TIME_GUARD_MIN
        || cal->time_guard > CAL_TIME_GUARD_MAX
        || cal->response_guard_us < CAL_RESPONSE_GUARD_MIN_US
        || cal->response_guard_us > CAL_RESPONSE_GUARD_MAX_US
        || cal->capture_edge_guard_us > CAL_CAPTURE_EDGE_GUARD_MAX_US
        || !is_positive(cal->bias_v)
        || !is_positive(cal->hi_offset_v)
        || !is_non_negative(cal->lo_offset_v)) {
        return false;
    }

    /* Parametres par voie (incidente / reflechie) et par gamme (normale / sensible) */
    for (unsigned ch = 0u; ch < RF_CHANNEL_COUNT; ch++) {
        if (!is_positive(cal->rms_a_mv_sqrtw[ch])
            || !is_non_negative(cal->rms_b_mv[ch])
            || !is_non_negative(cal->rms_error_mv[ch])
            || !is_non_negative(cal->fast_error_v[ch])) {
            return false;
        }
        for (unsigned range = 0u; range < RF_RANGE_COUNT; range++) {
            if (!is_positive(cal->fast_min_v_sqrtw[ch][range])) {
                return false;
            }
        }
    }

    return true;
}

void fw_init(fw_core *core, const fw_calibration *cal, const fw_io *io,
             bool allow_bench, uint32_t now_us)
{
    memset(core, 0, sizeof(*core));
    core->cal               = cal;
    core->io                = *io;
    core->allow_bench       = allow_bench;
    core->state             = FW_BOOT;
    core->history_uncertain = true;
    core->profile_valid     = fw_profile_usable(core);

    /* Scelle immediatement le CRC de la calibration en flash. */
    fw_integrity_seal_calibration(core);

    if (core->profile_valid) {
        core->k_mv = cal->mcu_vdda_upper_mv / ADC_12BIT_FULL_SCALE_F;
        for (unsigned ch = 0u; ch < RF_CHANNEL_COUNT; ch++) {
            core->inv_a[ch] = 1.0f / cal->rms_a_mv_sqrtw[ch];
        }
    }

    core->now_us          = now_us;
    core->boot_us         = now_us;
    core->quiet_since_us  = now_us;
    core->last_adc_us     = now_us;
    core->last_host_us    = now_us;
    core->short_window_ms = CFG_DEFAULT_SHORT_WINDOW_MS;

    /*
     * Exposition anterieure au demarrage inconnue : on initialise les 10 s
     * d'historique au pire cas (100 W en continu) afin d'imposer 10 s de
     * silence observe avant toute premiere configuration.
     */
    for (unsigned i = 0u; i < FW_HISTORY_MS; i++) {
        core->bins_uj[i] = BOOT_BIN_WORST_CASE_UJ;
    }
    core->long_uj  = (uint64_t)BOOT_BIN_WORST_CASE_UJ * FW_HISTORY_MS;
    core->short_uj = (uint64_t)BOOT_BIN_WORST_CASE_UJ * core->short_window_ms;

    drive_outputs(core, false, false);
    core->io.set_ranges(core->io.user, 0u);
}

/* ============================================================================
 * 4. Transitions de securite (defaut, arret, acquittement, heartbeat, entrees)
 * ============================================================================ */

void fw_fault(fw_core *core, uint32_t fault_bits)
{
    /* Les defauts d'acquisition, de temps ou d'integrite rendent l'historique incertain. */
    if ((fault_bits & FAULTS_INVALIDATING_HISTORY) != 0u) {
        core->history_uncertain = true;
    }

    core->dac_busy       = false; /* Abandonne toute programmation DAC en cours */
    core->quiet_tracking = false;
    core->quiet_since_us = core->now_us;
    core->faults        |= fault_bits;
    core->configured     = false;
    core->state          = FW_FAULT;

    drive_outputs(core, false, false);
}

void fw_stop(fw_core *core)
{
    core->dac_busy   = false;
    core->configured = false;

    drive_outputs(core, false, false);

    if (core->state != FW_FAULT) {
        core->state = FW_SAFE;
    }
}

void fw_heartbeat(fw_core *core, uint32_t now_us)
{
    core->last_host_us   = now_us;
    core->heartbeat_seen = true;
}

bool fw_clear(fw_core *core, uint32_t now_us)
{
    if (core->state != FW_FAULT
        || !core->monitor_ok
        || (core->inputs & INPUTS_UNSAFE_FOR_IDLE) != 0u) {
        return false;
    }

    /* Ne jamais effacer l'historique de dose, le temps de silence ou la calibration. */
    core->faults              = 0u;
    core->invariant_violation = 0u;
    core->configured          = false;
    core->state               = FW_SAFE;
    core->last_adc_us         = now_us;

    drive_outputs(core, false, false);
    return true;
}

void fw_inputs(fw_core *core, uint32_t input_bits)
{
    core->inputs = input_bits;

    if ((input_bits & I_OV) != 0u
        && (core->state == FW_FIRING || core->state == FW_READY)) {
        fw_fault(core, F_HW_TRIP);
    }
    if ((input_bits & I_GATE_OUT) != 0u && core->state != FW_FIRING) {
        fw_fault(core, F_GATE);
    }
    if (core->state == FW_FIRING && (input_bits & I_ARMED) == 0u) {
        fw_fault(core, F_ARM_LOST);
    }
    if (core->configured
        && core->state >= FW_WAIT_ACK
        && core->state <= FW_FIRING) {
        if (decode_range_inputs(input_bits) != core->output.ranges) {
            fw_fault(core, F_RANGE);
        }
    }
}

/* ============================================================================
 * 5. Configuration d'un tir et programmation asynchrone du DAC80504
 * ============================================================================ */

bool fw_configure(fw_core *core, const fw_config *cfg, uint32_t digest, uint32_t now_us)
{
    /* Une demande de configuration retire toujours les deux permissions avant analyse. */
    fw_stop(core);

    if (core->state == FW_FAULT
        || !fw_profile_usable(core)
        || !core->monitor_ok
        || !core->heartbeat_seen) {
        return false;
    }

    const fw_calibration *cal = core->cal;
    if (!config_parameters_valid(cal, cfg)) {
        return false;
    }

    /* Verification de l'etat de silence et de la maturite de l'historique d'exposition. */
    const uint32_t required_quiet_us = core->history_uncertain
                                     ? QUIET_HISTORY_UNCERTAIN_US
                                     : QUIET_NORMAL_US;
    if ((core->inputs & INPUTS_UNSAFE_FOR_IDLE) != 0u
        || !core->quiet_tracking
        || elapsed_us(now_us, core->quiet_since_us) < required_quiet_us
        || core->history_ticks < FW_HISTORY_MS) {
        return false;
    }

    /*
     * Conversion des plafonds acoustiques FDA en plafonds de puissance electrique :
     *   - MI    = p_deratee / sqrt(f0_MHz)  =>  P_MI    = MI^2 * f0_MHz / (p^2 / W)
     *   - ISPPA = (I / W) * P_crete         =>  P_ISPPA = ISPPA / (I / W)
     *   - ISPTA = (I / W) * P_moy_10s       =>  P_ISPTA = ISPTA / (I / W)
     */
    fw_outputs out = { 0 };
    const float freq_mhz       = (float)cfg->frequency_hz / US_PER_SECOND_F;
    const float mi_power_w     = (cfg->mi_max * cfg->mi_max * freq_mhz)
                               / cal->pressure_squared_mpa2_per_w;
    const float isppa_power_w  = cfg->isppa_max / cal->intensity_wcm2_per_w;
    const float ispta_power_w  = cfg->ispta_max / cal->intensity_wcm2_per_w;

    out.peak_w[0]     = fminf(cfg->forward_peak_w, fminf(mi_power_w, isppa_power_w));
    out.peak_w[1]     = cfg->reflected_peak_w;
    out.short_limit_w = cfg->short_average_w;
    out.long_limit_w  = fminf(cfg->long_average_w, ispta_power_w);

    if (!is_positive(out.peak_w[0])
        || !is_positive(out.long_limit_w)
        || !compute_channel_thresholds(cal, 0u, out.peak_w[0], &out)
        || !compute_channel_thresholds(cal, 1u, out.peak_w[1], &out)) {
        return false;
    }

    /* Recalcule la somme glissante sur la nouvelle fenetre courte demandee. */
    core->short_window_ms = cfg->short_window_ms;
    core->short_uj        = 0u;
    for (unsigned i = 0u; i < core->short_window_ms; i++) {
        const unsigned idx = (core->history_index + FW_HISTORY_MS - 1u - i) % FW_HISTORY_MS;
        core->short_uj += core->bins_uj[idx];
    }

    if (!exposure_windows_ok(core, out.short_limit_w, out.long_limit_w, out.peak_w[0])) {
        return false;
    }

    /* Configuration validee : application des gammes, scellement CRC, lancement du DAC. */
    core->cfg           = *cfg;
    core->config_digest = digest;
    core->output        = out;
    core->configured    = true;
    core->io.set_ranges(core->io.user, out.ranges);

    fw_integrity_seal(core);

    core->readback_good_frames = 0u;
    core->phase_us             = now_us;
    core->checked_generation   = core->monitor_generation;
    core->state                = FW_PREPARING;

    /* Programmation asynchrone du DAC80504 (terminee pas a pas par fw_dac_service). */
    core->dac_busy       = true;
    core->dac_started_us = now_us;
    core->io.dac_start(core->io.user, out.dac);
    return true;
}

void fw_dac_service(fw_core *core, uint32_t now_us)
{
    if (!core->dac_busy) {
        return;
    }
    if (elapsed_us(now_us, core->dac_started_us) > DAC_PROGRAMMING_TIMEOUT_US) {
        fw_fault(core, F_DAC);
        return;
    }

    const fw_dac_status status = core->io.dac_step(core->io.user);
    if (status == FW_DAC_BUSY) {
        return;
    }
    if (status == FW_DAC_FAILED) {
        fw_fault(core, F_DAC);
        return;
    }

    /* Tous les seuils sont verrouilles (LDAC) : demarre la fenetre de stabilisation/relecture. */
    core->dac_busy             = false;
    core->phase_us             = now_us;
    core->readback_good_frames = 0u;
    core->checked_generation   = core->monitor_generation;
}

/* ============================================================================
 * 6. Traitement des echantillons ADC rapide (ADL5511 -> puissance RMS)
 * ============================================================================ */

void fw_sample(fw_core *core, uint16_t raw_fwd, uint16_t raw_ref)
{
    const uint16_t raw[RF_CHANNEL_COUNT] = { raw_fwd, raw_ref };

    for (unsigned ch = 0u; ch < RF_CHANNEL_COUNT; ch++) {
        if (raw[ch] >= ADC_SATURATION_CODE) {
            fw_fault(core, F_ADC_OVERRUN);
            return;
        }
        if (!core->profile_valid) {
            continue;
        }

        /*
         * Conversion conservative ADC -> puissance electrique [W] :
         *   V_mv   = raw * (VDDA_max / 4095)
         *   sqrt_P = max(V_mv - b + err, 0) / a_min
         *   P_W    = max(sqrt_P^2 * rms_power_guard, rms_floor_w)
         */
        const float mv     = (float)raw[ch] * core->k_mv;
        const float sqrt_p = max_f(mv - core->cal->rms_b_mv[ch] + core->cal->rms_error_mv[ch], 0.0f)
                           * core->inv_a[ch];
        const float power_w = max_f(sqrt_p * sqrt_p * core->cal->rms_power_guard,
                                    core->cal->rms_floor_w);

        if (!isfinite(power_w) || power_w > MAX_PLAUSIBLE_POWER_W) {
            fw_fault(core, F_INTERNAL);
            return;
        }

        core->measured_w[ch] = power_w;
        core->raw_mv[ch]     = mv;
        core->sampled        = true;

        if (ch == 0u) {
            core->bin_measured_j += power_w * SAMPLE_PERIOD_S;
        } else {
            core->bin_measured_ref_j += power_w * SAMPLE_PERIOD_S;
        }

        if (core->state == FW_FIRING && power_w > core->output.peak_w[ch]) {
            fw_fault(core, F_RMS_PEAK);
        }
    }
}

/* Recopie les accumulateurs locaux de fw_sample_block() dans l'etat du coeur. */
static void commit_block_accumulators(fw_core *core, float acc_fwd, float acc_ref,
                                      float meas_fwd, float meas_ref,
                                      float mv_fwd, float mv_ref)
{
    core->bin_measured_j     = acc_fwd;
    core->bin_measured_ref_j = acc_ref;
    core->measured_w[0]      = meas_fwd;
    core->measured_w[1]      = meas_ref;
    core->raw_mv[0]          = mv_fwd;
    core->raw_mv[1]          = mv_ref;
    core->sampled            = true;
}

/*
 * Version optimisee de fw_sample() sur un demi-tampon DMA (100 paires / 500 us).
 * Les constantes de calibration sont sorties de la boucle pour tenir largement
 * dans le budget temps reel sur Cortex-M4F.
 */
void fw_sample_block(fw_core *core, const uint16_t *pairs, unsigned pair_count)
{
    if (!core->profile_valid) {
        for (unsigned i = 0u; i < RF_CHANNEL_COUNT * pair_count; i++) {
            if (pairs[i] >= ADC_SATURATION_CODE) {
                fw_fault(core, F_ADC_OVERRUN);
                return;
            }
        }
        return;
    }

    const fw_calibration *cal = core->cal;
    const float k_mv          = core->k_mv;
    const float guard         = cal->rms_power_guard;
    const float floor_w       = cal->rms_floor_w;
    const float offset_mv[RF_CHANNEL_COUNT] = {
        cal->rms_error_mv[0] - cal->rms_b_mv[0],
        cal->rms_error_mv[1] - cal->rms_b_mv[1]
    };
    const float inv_slope[RF_CHANNEL_COUNT] = { core->inv_a[0], core->inv_a[1] };
    const bool firing                       = (core->state == FW_FIRING);
    const float peak_limit[RF_CHANNEL_COUNT] = { core->output.peak_w[0], core->output.peak_w[1] };

    float acc_fwd  = core->bin_measured_j;
    float acc_ref  = core->bin_measured_ref_j;
    float meas_fwd = core->measured_w[0];
    float meas_ref = core->measured_w[1];
    float mv_fwd   = core->raw_mv[0];
    float mv_ref   = core->raw_mv[1];

    for (unsigned i = 0u; i < pair_count; i++) {
        for (unsigned ch = 0u; ch < RF_CHANNEL_COUNT; ch++) {
            const uint16_t raw = pairs[(RF_CHANNEL_COUNT * i) + ch];

            if (raw >= ADC_SATURATION_CODE) {
                commit_block_accumulators(core, acc_fwd, acc_ref, meas_fwd, meas_ref, mv_fwd, mv_ref);
                fw_fault(core, F_ADC_OVERRUN);
                return;
            }

            const float mv      = (float)raw * k_mv;
            const float sqrt_p  = max_f(mv + offset_mv[ch], 0.0f) * inv_slope[ch];
            const float power_w = max_f(sqrt_p * sqrt_p * guard, floor_w);

            if (!isfinite(power_w) || power_w > MAX_PLAUSIBLE_POWER_W) {
                commit_block_accumulators(core, acc_fwd, acc_ref, meas_fwd, meas_ref, mv_fwd, mv_ref);
                fw_fault(core, F_INTERNAL);
                return;
            }

            if (ch == 0u) {
                meas_fwd = power_w;
                mv_fwd   = mv;
                acc_fwd += power_w * SAMPLE_PERIOD_S;
            } else {
                meas_ref = power_w;
                mv_ref   = mv;
                acc_ref += power_w * SAMPLE_PERIOD_S;
            }

            if (firing && power_w > peak_limit[ch]) {
                commit_block_accumulators(core, acc_fwd, acc_ref, meas_fwd, meas_ref, mv_fwd, mv_ref);
                fw_fault(core, F_RMS_PEAK);
                return;
            }
        }
    }

    commit_block_accumulators(core, acc_fwd, acc_ref, meas_fwd, meas_ref, mv_fwd, mv_ref);
}

/* ============================================================================
 * 7. Surveillance externe (MCP3208), rails MCU, conditions et seuil V_DET_HI
 * ============================================================================ */

void fw_monitor(fw_core *core, const uint16_t raw[MONITOR_CHANNEL_COUNT], uint32_t now_us)
{
    for (unsigned ch = 0u; ch < MONITOR_CHANNEL_COUNT; ch++) {
        if (raw[ch] > ADC_12BIT_MAX_CODE) {
            fw_fault(core, F_INTERNAL);
            return;
        }
        core->monitor[ch] = raw[ch];
    }

    core->last_monitor_us = now_us;
    core->monitor_generation++;

    /* Verification des rails 5 V (CH6) et 3,3 V (CH7) a travers leurs ponts 1/2. */
    const float mv_per_lsb = core->cal->adc_ref_mv / ADC_12BIT_LEVELS_F;
    const float rail_5v_mv = (float)raw[MONITOR_CH_RAIL_5V] * mv_per_lsb * MONITOR_RAIL_DIVIDER_INV;
    const float rail_3v_mv = (float)raw[MONITOR_CH_RAIL_3V3] * mv_per_lsb * MONITOR_RAIL_DIVIDER_INV;

    core->monitor_ok = (rail_5v_mv >= MCP_RAIL_5V_MIN_MV && rail_5v_mv <= MCP_RAIL_5V_MAX_MV
                     && rail_3v_mv >= MCP_RAIL_3V3_MIN_MV && rail_3v_mv <= MCP_RAIL_3V3_MAX_MV);

    if (!core->monitor_ok && (core->configured || core->state == FW_FIRING)) {
        fw_fault(core, F_RAIL);
    }

    /* Verification independante des 4 seuils DAC (CH2..CH5) une fois le DAC stabilise. */
    const bool ready_for_readback = core->configured
                                 && !core->dac_busy
                                 && (core->state != FW_PREPARING
                                     || elapsed_us(now_us, core->phase_us) >= DAC_SETTLE_BEFORE_READBACK_US);
    if (ready_for_readback) {
        for (unsigned j = 0u; j < DAC_CHANNEL_COUNT; j++) {
            const float measured_mv = (float)raw[MONITOR_CH_DAC_FIRST + j] * mv_per_lsb;
            const float expected_mv = MV_PER_VOLT * core->output.threshold_v[j];

            if (fabsf(measured_mv - expected_mv) > core->cal->readback_tolerance_mv) {
                fw_fault(core, F_DAC);
                return;
            }
        }
        if (core->readback_good_frames < DAC_READBACK_MIN_GOOD_FRAMES) {
            core->readback_good_frames++;
        }
    }
}

void fw_rails(fw_core *core, const uint16_t raw[RAIL_CHANNEL_COUNT],
              uint16_t vref_raw, uint16_t vref_cal, uint32_t now_us)
{
    if (vref_raw == 0u || vref_cal == 0u
        || vref_raw > ADC_12BIT_MAX_CODE || vref_cal > ADC_12BIT_MAX_CODE) {
        fw_fault(core, F_INTERNAL);
        return;
    }
    for (unsigned j = 0u; j < RAIL_CHANNEL_COUNT; j++) {
        if (raw[j] > ADC_12BIT_MAX_CODE) {
            fw_fault(core, F_INTERNAL);
            return;
        }
    }

    /* VDDA reelle de la Nucleo deduite de la reference interne STM32 VREFINT. */
    const float vdda_v = STM32_VREFINT_CAL_V * ((float)vref_cal / (float)vref_raw);
    uint8_t bad_mask   = 0u;

    core->rails_vdda = vdda_v;

    for (unsigned j = 0u; j < RAIL_CHANNEL_COUNT; j++) {
        const float rail_v = ((float)raw[j] * vdda_v / ADC_12BIT_LEVELS_F) / RAIL_DIVIDER_RATIO[j];
        core->rails_v[j]   = rail_v;

        if (!(rail_v >= RAIL_MIN_V[j] && rail_v <= RAIL_MAX_V[j])) {
            bad_mask |= (uint8_t)(1u << j);
        }
    }

    if (!(vdda_v >= RAIL_VDDA_MIN_V && vdda_v <= RAIL_VDDA_MAX_V)) {
        bad_mask |= FW_RAIL_VDDA;
    }

    /* Recoupement diagnostic avec le MCP3208 (CH6 = 5 V/2, CH7 = 3,3 V/2) : ne coupe pas. */
    if (core->monitor_generation != 0u) {
        const float v_per_lsb = (core->cal->adc_ref_mv / ADC_12BIT_LEVELS_F) / MV_PER_VOLT;
        const float mcp_5v_v  = (float)core->monitor[MONITOR_CH_RAIL_5V] * v_per_lsb * MONITOR_RAIL_DIVIDER_INV;
        const float mcp_3v_v  = (float)core->monitor[MONITOR_CH_RAIL_3V3] * v_per_lsb * MONITOR_RAIL_DIVIDER_INV;

        if (fabsf(mcp_5v_v - core->rails_v[2]) > RAIL_XCHECK_5V_TOL_V) {
            bad_mask |= FW_RAIL_X5V;
        }
        if (fabsf(mcp_3v_v - core->rails_v[3]) > RAIL_XCHECK_3V3_TOL_V) {
            bad_mask |= FW_RAIL_X3V3;
        }
    }

    core->rails_bad     = bad_mask;
    core->rails_seen    = true;
    core->last_rails_us = now_us;

    /* Deux lectures consecutives hors fenetre sur les rails physiques -> F_RAIL si configure. */
    if ((bad_mask & RAIL_FAULT_MASK) != 0u) {
        core->rails_strikes = saturate_inc(core->rails_strikes);
    } else {
        core->rails_strikes = 0u;
    }

    if (core->rails_strikes >= RAIL_STRIKES_TO_FAULT
        && (core->configured || core->state == FW_FIRING)) {
        fw_fault(core, F_RAIL);
    }
}

void fw_conditions(fw_core *core, uint32_t physical_bits, uint32_t now_us)
{
    uint32_t ok = physical_bits & FW_COND_PHYSICAL;

    if (((core->inputs & I_RANGE1) != 0u) == ((core->output.ranges & 1u) != 0u)) {
        ok |= FW_COND_GAIN_J1;
    }
    if (((core->inputs & I_RANGE2) != 0u) == ((core->output.ranges & 2u) != 0u)) {
        ok |= FW_COND_GAIN_J2;
    }
    if ((core->inputs & I_OV) == 0u) {
        ok |= FW_COND_OV;
    }
    if ((core->inputs & I_ARMED) != 0u) {
        ok |= FW_COND_ARMED;
    }

    if (!core->cond_seen || ok != core->cond_ok) {
        core->cond_changes++;
    }
    core->cond_ok      = (uint16_t)ok;
    core->cond_seen    = true;
    core->last_cond_us = now_us;
}

void fw_vdet(fw_core *core, uint16_t raw, uint32_t now_us)
{
    if (raw > ADC_12BIT_MAX_CODE || !(core->rails_vdda > 0.0f)) {
        return;
    }

    core->vdet_hi_v    = ((float)raw * core->rails_vdda) / ADC_12BIT_LEVELS_F;
    core->vdet_half_v  = core->vdet_hi_v - FW_VBIAS_RF_V;
    core->last_vdet_us = now_us;
    core->vdet_seen    = true;
}

/* ============================================================================
 * 8. Integration de dose 1 ms, boucle periodique et demarrage du tir
 * ============================================================================ */

void fw_tick_ms(fw_core *core, uint32_t now_us, uint32_t gate_on_us, uint32_t edges)
{
    core->now_us = now_us;

    if (gate_on_us > MAX_GATE_ON_PER_TICK_US || edges > MAX_GATE_EDGES_PER_TICK) {
        fw_fault(core, F_TIMING);
        return;
    }

    /*
     * Double comptabilisation conservative de l'energie de la milliseconde :
     *   1. Energie mesuree par l'ADC rapide (`measured_uj`),
     *   2. Borne superieure independante calculee depuis le temps materiel de
     *      GATE et le plafond crete programme (`gate_bound_uj`).
     * On retient le MAXIMUM des deux, arrondi a l'entier superieur (uJ).
     */
    const float measured_uj = core->bin_measured_j * US_PER_SECOND_F;
    float gate_bound_uj     = 0.0f;

    if (core->output.peak_w[0] > 0.0f) {
        const float guarded_gate_us = ((float)gate_on_us
                                    + ((float)edges * (float)core->cal->capture_edge_guard_us))
                                    * core->cal->time_guard;
        gate_bound_uj = core->output.peak_w[0] * fminf(guarded_gate_us, MAX_GUARDED_GATE_US);
    }

    const float bin_energy_f = max_f(measured_uj, gate_bound_uj);
    if (!isfinite(bin_energy_f) || bin_energy_f > MAX_BIN_ENERGY_UJ) {
        fw_fault(core, F_INTERNAL);
        return;
    }

    uint32_t bin_uj = (uint32_t)bin_energy_f;
    if ((float)bin_uj < bin_energy_f) {
        bin_uj++; /* Arrondi conservateur vers le haut */
    }

    /* Mise a jour des sommes glissantes (fenetre courte et fenetre longue 10 s). */
    const uint32_t idx        = core->history_index;
    const unsigned short_old  = (idx + FW_HISTORY_MS - core->short_window_ms) % FW_HISTORY_MS;

    if (core->short_uj < core->bins_uj[short_old] || core->long_uj < core->bins_uj[idx]) {
        fw_fault(core, F_INTERNAL);
        return;
    }

    core->short_uj -= core->bins_uj[short_old];
    core->short_uj += bin_uj;
    core->long_uj  -= core->bins_uj[idx];
    core->long_uj  += bin_uj;
    core->bins_uj[idx] = bin_uj;

    core->history_index = (idx + 1u) % FW_HISTORY_MS;
    if (core->history_ticks < FW_HISTORY_MS) {
        core->history_ticks++;
    }

    core->last_mean_w[0] = (float)core->short_uj / ((float)core->short_window_ms * US_PER_MS_F);
    core->last_mean_w[1] = (float)core->long_uj / HISTORY_DURATION_US_F;

    core->bin_measured_j     = 0.0f;
    core->bin_measured_ref_j = 0.0f;

    /* Suivi du temps de silence continu (requis pour lever `history_uncertain` et BOOT -> SAFE). */
    const float quiet_ceiling_w = max_f(core->cal->rms_floor_w * QUIET_POWER_FLOOR_FACTOR,
                                        QUIET_POWER_MIN_W);
    const bool is_quiet = ((core->inputs & INPUTS_RF_OR_GATE) == 0u)
                       && (core->measured_w[0] < quiet_ceiling_w);

    if (!is_quiet) {
        core->quiet_since_us = now_us;
        core->quiet_tracking = false;
    } else if (!core->quiet_tracking) {
        core->quiet_since_us = now_us;
        core->quiet_tracking = true;
    }

    if (core->history_ticks == FW_HISTORY_MS
        && core->quiet_tracking
        && elapsed_us(now_us, core->quiet_since_us) >= QUIET_HISTORY_UNCERTAIN_US) {
        core->history_uncertain = false;
        if (core->state == FW_BOOT) {
            core->state = FW_SAFE;
        }
    }

    /* Autodiagnostic des detecteurs RF (bloque haut, bloque bas, voie rapide aveugle). */
    if (!check_detector_health(core, measured_uj, gate_on_us)) {
        return;
    }
    core->sampled = false;

    /* Controle des limites moyennes en cours de tir, avec reserve d'arret materiel. */
    if (core->state == FW_FIRING) {
        const float guard_uj      = core->output.peak_w[0] * (float)core->cal->response_guard_us;
        const float long_guard_uj = (core->output.long_limit_w < core->output.peak_w[0]) ? guard_uj : 0.0f;
        const float short_guard_uj = (core->output.short_limit_w < core->output.peak_w[0]) ? guard_uj : 0.0f;

        if ((float)core->long_uj + long_guard_uj > core->output.long_limit_w * HISTORY_DURATION_US_F) {
            fw_fault(core, F_MEAN_LONG);
        } else if ((float)core->short_uj + short_guard_uj
                   > core->output.short_limit_w * (float)core->short_window_ms * US_PER_MS_F) {
            fw_fault(core, F_MEAN_SHORT);
        }
    }
}

void fw_poll(fw_core *core, uint32_t now_us)
{
    core->now_us = now_us;

    /* 1. Verification des invariants d'etat a chaque tour de boucle. */
    const fw_invariant violation = fw_check_invariants(core);
    if (violation != INV_OK) {
        core->invariant_violation = (uint8_t)violation;
        fw_fault(core, F_INTEGRITY);
        return;
    }

    /* 2. Fraicheur de l'ADC rapide interne (max 1,5 ms). */
    if (elapsed_us(now_us, core->last_adc_us) > ADC_FAST_STALE_US) {
        fw_fault(core, F_ADC_STALE);
        return;
    }

    /* 3. RF presente sans aucune gate (ampli bloque ON) -> defaut F_RF_STUCK apres 2 ms. */
    const bool rf_without_gate = ((core->inputs & I_RF_PRESENT) != 0u)
                              && ((core->inputs & (I_GATE_IN | I_GATE_OUT)) == 0u);
    if (rf_without_gate) {
        if (!core->rf_stuck_tracking) {
            core->rf_stuck_tracking = true;
            core->rf_stuck_since_us = now_us;
        } else if (elapsed_us(now_us, core->rf_stuck_since_us) >= FW_RF_STUCK_US) {
            fw_fault(core, F_RF_STUCK);
            return;
        }
    } else {
        core->rf_stuck_tracking = false;
    }

    /* 4. Fraicheur du MCP3208 et du heartbeat PC lorsqu'une configuration est active. */
    if (core->configured && elapsed_us(now_us, core->last_monitor_us) > ADC_MONITOR_STALE_US) {
        fw_fault(core, F_ADC_STALE);
        return;
    }
    if (core->configured
        && (!core->heartbeat_seen
            || elapsed_us(now_us, core->last_host_us) > (core->cfg.host_timeout_ms * US_PER_MS))) {
        fw_fault(core, F_HOST_LOST);
        return;
    }

    /* 5. Fin de preparation (DAC termine + 30 ms + 2 relectures MCP3208 valides) -> CONFIG_VALID. */
    if (core->state == FW_PREPARING
        && !core->dac_busy
        && elapsed_us(now_us, core->phase_us) >= PREPARE_SETTLE_US
        && core->readback_good_frames >= DAC_READBACK_MIN_GOOD_FRAMES) {
        drive_outputs(core, false, true);
        core->state    = FW_WAIT_ACK;
        core->phase_us = now_us;
    }

    /* 6. Controle des relais de gamme et suivi de l'entree materielle ARMED. */
    if ((core->state == FW_WAIT_ACK || core->state == FW_READY)
        && elapsed_us(now_us, core->phase_us) >= RANGE_ACK_SETTLE_US) {
        if (decode_range_inputs(core->inputs) != core->output.ranges) {
            fw_fault(core, F_RANGE);
            return;
        }
        core->state = ((core->inputs & I_ARMED) != 0u) ? FW_READY : FW_WAIT_ACK;
    }

    /* 7. Fin normale du tir a l'echeance demandee (doublon logiciel de TIM5_CCR1). */
    if (core->state == FW_FIRING && elapsed_us(now_us, core->shot_start_us) >= core->cfg.duration_us) {
        fw_stop(core);
    }
}

bool fw_start(fw_core *core, uint32_t digest, uint32_t now_us)
{
    fw_poll(core, now_us);

    /* Dernier controle d'integrite memoire avant d'activer la sortie Out. */
    if (!fw_integrity_verify_critical(core) || !fw_integrity_verify_calibration(core)) {
        fw_fault(core, F_INTEGRITY);
        return false;
    }

    if (core->state != FW_READY
        || !core->configured
        || digest != core->config_digest
        || !core->monitor_ok
        || (core->inputs & INPUTS_UNSAFE_FOR_IDLE) != 0u
        || (core->inputs & I_ARMED) == 0u
        || !exposure_windows_ok(core, core->output.short_limit_w,
                                core->output.long_limit_w, core->output.peak_w[0])) {
        return false;
    }

    core->shot_start_us = now_us;
    core->state         = FW_FIRING;
    drive_outputs(core, true, true);
    return true;
}
