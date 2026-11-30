#ifndef FW_BOARD_H
#define FW_BOARD_H
#include "safety_core.h"
#include "devices.h"
bool board_init(void);
/* Demarre l'acquisition ADC (TIM2 + DMA) : a appeler juste avant la boucle principale, une fois fw_init termine. */
void board_sampling_start(void);
/* Octets libres dans le tampon d'emission UART. */
unsigned board_uart_free(void);
uint32_t board_now_us(void);
void board_delay_us(uint32_t);
uint32_t board_inputs(void);
/* Recopies des conditions de CLEAR_N (PA11 PWR5_OK, PA12 HW_SUPPLY_OK, PB7 WD_OK, PC12 TRX_CUT_OK, PC11 CONFIG_OK, PD2 CLEAR_N) : bits FW_COND_*, 1 = OK. */
uint32_t board_conditions(void);
uint32_t board_take_faults(void);
void board_emergency(uint32_t);
bool board_clear_kill(void);
/* PA_PWR_REQ (PC10, J14 pastille 2) : demande de fermeture du contacteur secteur de l'ampli ; bas au demarrage (rappel au repos sur la carte). */
void board_pa_power(bool);
void board_set_duration(uint32_t);
void board_outputs(void *,bool,bool);
void board_ranges(void *,uint8_t);
/* Programmation du DAC en etapes : board_dac_start() lance, board_dac_step() avance d'une etape (voir devices.h). */
void board_dac_start(void *,const uint16_t [4]);
fw_dac_status board_dac_step(void *);
/* Garde de pile : arm au demarrage, ok() a verifier regulierement (faux = debordement de pile). */
void board_stack_guard_arm(void);
bool board_stack_guard_ok(void);
/* Vrai si le MCU a redemarre sans l'avoir demande (watchdog, reset logiciel, basse consommation). Efface l'indicateur. */
bool board_take_unexpected_reset(void);
const fw_bus *board_bus(void);
/* Lecture des 4 rails, de V_DET_HI_MON (seuil de detection RF, PC4) et de VREFINT (ADC1, groupe injecte). Bloque ~100 us : a ne faire qu'au repos (jamais en tir). */
bool board_rails_read(uint16_t raw[4],uint16_t *vdet_raw,uint16_t *vref_raw,uint16_t *vref_cal);
bool board_adc_block(unsigned *,const uint16_t **,uint32_t *);
void board_adc_done(unsigned);
void board_gate_snapshot(uint64_t *,uint32_t *);
bool board_uart_pop(uint8_t *);
bool board_uart_write(const uint8_t *,unsigned);
void board_watchdog_service(void);
void board_internal_watchdog_service(void);
bool board_deadline_stopped(void);
bool board_outputs_match(const fw_outputs *);
/* MRI TR trigger (PB6 / TIM4_CH1): monitoring only, never used by the safety decision. */
bool board_tr_pop(uint32_t *index,uint32_t *stamp_us,uint32_t *interval_us);
void board_tr_counts(uint32_t *rejected,uint32_t *dropped);
#endif
