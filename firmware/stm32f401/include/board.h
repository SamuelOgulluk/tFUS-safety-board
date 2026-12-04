/*
 * Couche d'abstraction materielle STM32F401RE (NUCLEO-F401RE + carte de securite).
 *
 * Regroupe la configuration des horloges (80 MHz sur MCO ST-LINK), des GPIO,
 * de l'acquisition ADC1/DMA2 (200 kS/s), des captures TIM4 (GATE + TR IRM),
 * de l'horloge 1 us et echeance de tir TIM5, du bus SPI2 (DAC80504 + MCP3208),
 * de l'UART hote, des deux watchdogs (externe + IWDG) et de la garde de pile.
 */

#ifndef FW_BOARD_H
#define FW_BOARD_H

#include "devices.h"
#include "safety_core.h"

/* ============================================================================
 * 1. Initialisation, horloge et acquisition
 * ============================================================================ */

bool board_init(void);

/* Demarre TIM2 + DMA2_Stream0 (a appeler apres fw_init(), juste avant la boucle). */
void board_sampling_start(void);

uint32_t board_now_us(void);
void board_delay_us(uint32_t microseconds);

/* ============================================================================
 * 2. Entrees, sorties, securite d'urgence et contacteur PA
 * ============================================================================ */

uint32_t board_inputs(void);

/* Recopies GPIO des conditions de CLEAR_N (bits FW_COND_PHYSICAL, 1 = OK). */
uint32_t board_conditions(void);

uint32_t board_take_faults(void);

/* Coupure immediate callable depuis les interruptions critiques et HardFault. */
void board_emergency(uint32_t fault_bits);

bool board_clear_kill(void);

/* PA_PWR_REQ (PC10, J14 pastille 2) : contacteur secteur de l'amplificateur. */
void board_pa_power(bool on);

void board_set_duration(uint32_t duration_us);
void board_outputs(void *user, bool out, bool config_valid);
void board_ranges(void *user, uint8_t range_bits);
bool board_outputs_match(const fw_outputs *expected);
bool board_deadline_stopped(void);

/* ============================================================================
 * 3. Bus SPI partage et programmation du DAC80504 en etapes
 * ============================================================================ */

const fw_bus *board_bus(void);

/*
 * Active les sorties vers la carte (SPI2, chip selects, LDAC, impulsion watchdog)
 * seulement quand son +3,3 V est present ; haute impedance sinon. A appeler en boucle.
 */
void board_io_service(void);
void board_dac_start(void *user, const uint16_t codes[4]);
fw_dac_status board_dac_step(void *user);

/* ============================================================================
 * 4. ADC rapide (DMA), mesure des rails (groupe injecte) et captures TIM4
 * ============================================================================ */

bool board_adc_block(unsigned *half, const uint16_t **pairs, uint32_t *stamp_us);
void board_adc_done(unsigned half);

/*
 * Lecture des 4 rails (12 V, 6,5 V, 5 V, 3,3 V), de V_DET_HI_MON (PC4) et de
 * VREFINT via le groupe injecte d'ADC1 (~100 us bloquant : jamais en tir).
 */
bool board_rails_read(uint16_t raw[4], uint16_t *vdet_raw,
                      uint16_t *vref_raw, uint16_t *vref_cal);

void board_gate_snapshot(uint64_t *total_us, uint32_t *edges);

/* Declencheur IRM TR (PB6 / TIM4_CH1) : surveillance seule, jamais de coupure. */
bool board_tr_pop(uint32_t *index, uint32_t *stamp_us, uint32_t *interval_us);
void board_tr_counts(uint32_t *rejected, uint32_t *dropped);

/* ============================================================================
 * 5. Liaison UART, watchdogs, garde de pile et cause de reset
 * ============================================================================ */

bool board_uart_pop(uint8_t *byte);
bool board_uart_write(const uint8_t *data, unsigned length);
unsigned board_uart_free(void);

void board_watchdog_service(void);
void board_internal_watchdog_service(void);

void board_stack_guard_arm(void);
bool board_stack_guard_ok(void);

/* Vrai si le MCU a redemarre anormalement (watchdog, soft reset, low-power). */
bool board_take_unexpected_reset(void);

#endif /* FW_BOARD_H */
