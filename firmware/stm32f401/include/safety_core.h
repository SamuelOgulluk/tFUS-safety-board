#ifndef SAFETY_CORE_H
#define SAFETY_CORE_H
#include <stdint.h>
#include <stdbool.h>
#define FW_HISTORY_MS 10000u
#define FW_RF_STUCK_US 2000u /* RF_PRESENT sans gate : l'ampli retombe en 0,5 us apres la gate (Tomco) ; 2 ms laisse une marge large */
#define FW_ADC_PAIRS_PER_BLOCK 100u
#define FW_SAMPLE_US 5u
#define FW_HOST_TIMEOUT_US 250000u
#define FW_CAL_QUALIFIED 1u
#define FW_CAL_BENCH 2u

typedef enum { FW_BOOT, FW_SAFE, FW_PREPARING, FW_WAIT_ACK, FW_READY, FW_FIRING, FW_FAULT } fw_state;
enum {
 F_HW_TRIP=1u<<0, F_ARM_LOST=1u<<1, F_ADC_OVERRUN=1u<<2,
 F_ADC_STALE=1u<<3, F_HOST_LOST=1u<<4, F_PROTOCOL=1u<<5,
 F_RAIL=1u<<6, F_DAC=1u<<7, F_RANGE=1u<<8,
 F_MEAN_SHORT=1u<<9, F_MEAN_LONG=1u<<10, F_RMS_PEAK=1u<<11,
 F_GATE=1u<<12, F_CAPTURE=1u<<13, F_UART=1u<<14,
 F_INTERNAL=1u<<15, F_TIMING=1u<<16, F_STOP=1u<<17,
 F_DETECTOR=1u<<18,
 F_STACK=1u<<19,     /* garde de pile ecrasee : debordement de pile detecte                          */
 F_INTEGRITY=1u<<20, /* donnees critiques ou calibration alterees, ou invariant d'etat viole         */
 F_FLOW=1u<<21,      /* une etape obligatoire de la boucle principale n'a pas ete executee à temps    */
 F_RESET=1u<<22,     /* demarrage apres une reinitialisation non commandee (watchdog, logiciel, ...) */
 F_RF_STUCK=1u<<23   /* RF_PRESENT sans aucune gate depuis plus de FW_RF_STUCK_US : l'ampli ignore la gate, le contacteur secteur est ouvert */
};
enum { I_ARMED=1u, I_OV=2u, I_RF_PRESENT=4u, I_GATE_IN=8u,
       I_GATE_OUT=16u, I_RANGE1=32u, I_RANGE2=64u,
       I_PA_REQ=128u, /* ajoute par app_status : demande PA_PWR_REQ (PC10) vers le contacteur secteur de l'ampli, pas une entree de carte */
       I_PA_READY=256u /* ajoute par app_status : PA_PWR_REQ actif depuis au moins FW_PA_SETTLE_US : START (deblocage de la gate) autorise */ };
typedef struct {
 uint32_t id, flags, frequency_hz;
 float rms_a_mv_sqrtw[2], rms_b_mv[2], rms_error_mv[2];
 float rms_power_guard, rms_floor_w, mcu_vdda_upper_mv, adc_ref_mv;
 float fast_min_v_sqrtw[2][2], fast_error_v[2], bias_v;
 float hi_offset_v, lo_offset_v, threshold_slope, dac_fs_v;
 float readback_tolerance_mv, maximum_power_w;
 float pressure_squared_mpa2_per_w, intensity_wcm2_per_w;
 float mi_limit, isppa_limit, ispta_limit;
 uint32_t response_guard_us, capture_edge_guard_us;
 float time_guard;
} fw_calibration;
typedef struct {
 uint32_t profile_id, frequency_hz, duration_us, short_window_ms;
 float forward_peak_w, reflected_peak_w, short_average_w, long_average_w;
 float mi_max, isppa_max, ispta_max;
 uint32_t host_timeout_ms;
} fw_config;
typedef struct {
 bool out, config_valid;
 uint8_t ranges;
 uint16_t dac[4];
 float threshold_v[4], peak_w[2], short_limit_w, long_limit_w;
} fw_outputs;
/* Etat d'une programmation du DAC, vu du coeur. */
typedef enum { FW_DAC_BUSY, FW_DAC_DONE, FW_DAC_FAILED } fw_dac_status;
typedef struct {
 void (*set_outputs)(void *user, bool out, bool config);
 void (*set_ranges)(void *user, uint8_t bits);
 /* Programmation du DAC en plusieurs etapes (voir devices.h) : dac_start() lance, dac_step() avance d'une etape. */
 void (*dac_start)(void *user, const uint16_t codes[4]);
 fw_dac_status (*dac_step)(void *user);
 void *user;
} fw_io;
typedef struct {
 fw_state state;
 uint32_t faults, now_us, boot_us, quiet_since_us, last_host_us, rf_stuck_since_us;
 uint32_t last_adc_us, last_monitor_us, phase_us, shot_start_us;
 uint32_t monitor_generation, checked_generation, config_digest;
 uint32_t history_index, history_ticks, short_window_ms;
 uint64_t long_uj, short_uj;
 uint32_t bins_uj[FW_HISTORY_MS];
 float bin_measured_j, bin_measured_ref_j;
 uint32_t bin_gate_us, bin_edges;
 float measured_w[2], last_mean_w[2];
 uint16_t monitor[8];
 uint32_t inputs;
 float raw_mv[2];
 float rails_v[4],rails_vdda; /* mesures MCU (12 V, 6,5 V, 5 V, 3,3 V) et alimentation de la Nucleo */
 uint32_t last_rails_us;uint8_t rails_bad,rails_strikes;bool rails_seen;
 uint16_t cond_ok;uint32_t cond_changes,last_cond_us;bool cond_seen; /* conditions de CLEAR_N : un bit a 1 = condition OK (voir FW_COND_*) */
 float vdet_hi_v,vdet_half_v;uint32_t last_vdet_us;bool vdet_seen; /* seuil de detection RF lu sur V_DET_HI_MON (PC4) : diagnostic seul */
 uint8_t det_hi, det_lo, det_blind;
 bool sampled;
 /* Programmation du DAC en etapes : vrai tant que les seuils ne sont pas tous ecrits et verifies. */
 bool dac_busy;
 uint32_t dac_started_us;
 /* Integrite : CRC des donnees critiques apres configuration, CRC de la calibration, et dernier invariant viole. */
 uint32_t crit_crc,cal_crc;
 bool crit_sealed;
 uint8_t invariant_violation;
 float k_mv,inv_a[2]; /* constantes precalculees : mV par code ; 1/pente RMS (evite deux divisions par echantillon) */
 bool allow_bench, configured, monitor_ok, heartbeat_seen, quiet_tracking, rf_stuck_tracking, profile_valid, history_uncertain;
 uint8_t readback_good_frames;
 fw_calibration const *cal;
 fw_config cfg;
 fw_outputs output;
 fw_io io;
} fw_core;
extern const fw_calibration fw_profile;
void fw_init(fw_core *, const fw_calibration *, const fw_io *, bool allow_bench, uint32_t now);
bool fw_profile_usable(const fw_core *);
bool fw_configure(fw_core *, const fw_config *, uint32_t digest, uint32_t now);
void fw_heartbeat(fw_core *, uint32_t now);
void fw_fault(fw_core *, uint32_t fault);
void fw_stop(fw_core *);
bool fw_clear(fw_core *, uint32_t now);
void fw_inputs(fw_core *, uint32_t inputs);
void fw_sample(fw_core *, uint16_t a, uint16_t b);
void fw_sample_block(fw_core *, const uint16_t *pairs, unsigned n);
void fw_monitor(fw_core *, const uint16_t raw[8], uint32_t now);
/* Surveillance des rails par le MCU, independante des regulateurs de la carte (diviseurs R198-R205 vers PC5/PA6/PA7/PB1).
   raw = codes 12 bits ; vref_raw = code VREFINT mesure ; vref_cal = code VREFINT usine a 3,3 V.
   rails_bad : bit0 12 V, bit1 6,5 V, bit2 5 V, bit3 3,3 V, bit4 alimentation Nucleo hors plage,
   bit5/bit6 ecart avec les voies 5 V / 3,3 V du MCP3208 (diagnostic seul). */
#define FW_RAIL_12V 1u
#define FW_RAIL_6V5 2u
#define FW_RAIL_5V 4u
#define FW_RAIL_3V3 8u
#define FW_RAIL_VDDA 16u
#define FW_RAIL_X5V 32u
#define FW_RAIL_X3V3 64u
void fw_rails(fw_core *, const uint16_t raw[4], uint16_t vref_raw, uint16_t vref_cal, uint32_t now);
/* Lecture du seuil de detection RF : V_DET_HI (U14) via R206/C208 sur PC4. A appeler apres fw_rails (utilise rails_vdda).
   vdet_half_v = V_DET_HI - VBIAS_RF nominal (1,25 V) : amplitude minimale detectee, aux tolerances pres. Diagnostic seul : ne coupe rien. */
#define FW_VBIAS_RF_V 1.25f
/* Conditions qui alimentent CLEAR_N (U74A, bits 0 a 7, dans cet ordre) + CLEAR_N et ARMED. Bit a 1 = OK.
   Lues sur des recopies 47 k (PWR5_OK, HW_SUPPLY_OK, WD_OK, TRX_CUT_OK, CONFIG_OK, CLEAR_N) ou deduites :
   GAIN_Jx_OK = demande de gamme == gamme constatee ; OV_OK = OV_TRIP_MON bas (niveau instantane). */
enum { FW_COND_PWR5=1u<<0, FW_COND_SUPPLY=1u<<1, FW_COND_WD=1u<<2, FW_COND_GAIN_J1=1u<<3, FW_COND_GAIN_J2=1u<<4,
       FW_COND_TRX=1u<<5, FW_COND_OV=1u<<6, FW_COND_CONFIG=1u<<7, FW_COND_CLEAR_N=1u<<8, FW_COND_ARMED=1u<<9,
       FW_COND_U74_MASK=0xffu, FW_COND_PHYSICAL=FW_COND_PWR5|FW_COND_SUPPLY|FW_COND_WD|FW_COND_TRX|FW_COND_CONFIG|FW_COND_CLEAR_N };
/* phys = bits FW_COND_PHYSICAL lus sur les GPIO ; a appeler apres fw_inputs. Diagnostic seul : ne coupe rien. */
void fw_conditions(fw_core *, uint32_t phys, uint32_t now);
void fw_vdet(fw_core *, uint16_t raw, uint32_t now);
void fw_tick_ms(fw_core *, uint32_t now, uint32_t gate_on_us, uint32_t edges);
void fw_poll(fw_core *, uint32_t now);
/* A appeler a chaque tour de la boucle principale : fait avancer la programmation du DAC d'une etape. */
void fw_dac_service(fw_core *, uint32_t now);
bool fw_start(fw_core *, uint32_t digest, uint32_t now);
#endif
