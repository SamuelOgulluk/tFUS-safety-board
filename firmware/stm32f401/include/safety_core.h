#ifndef SAFETY_CORE_H
#define SAFETY_CORE_H
#include <stdint.h>
#include <stdbool.h>
#define FW_HISTORY_MS 10000u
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
 F_DETECTOR=1u<<18
};
enum { I_ARMED=1u, I_OV=2u, I_RF_PRESENT=4u, I_GATE_IN=8u,
       I_GATE_OUT=16u, I_RANGE1=32u, I_RANGE2=64u,
       I_PA_REQ=128u /* ajoute par app_status : demande PA_PWR_REQ (PC10) vers le contacteur secteur de l'ampli, pas une entree de carte */ };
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
typedef struct {
 void (*set_outputs)(void *user, bool out, bool config);
 void (*set_ranges)(void *user, uint8_t bits);
 bool (*program_dac)(void *user, const uint16_t codes[4]);
 void *user;
} fw_io;
typedef struct {
 fw_state state;
 uint32_t faults, now_us, boot_us, quiet_since_us, last_host_us;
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
 uint8_t det_hi, det_lo, det_blind;
 bool sampled;
 bool allow_bench, configured, monitor_ok, heartbeat_seen, quiet_tracking, profile_valid, history_uncertain;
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
void fw_tick_ms(fw_core *, uint32_t now, uint32_t gate_on_us, uint32_t edges);
void fw_poll(fw_core *, uint32_t now);
bool fw_start(fw_core *, uint32_t digest, uint32_t now);
#endif
