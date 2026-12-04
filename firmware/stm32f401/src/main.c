/*
 * Boucle principale du firmware de la carte de securite STM32F401RE.
 *
 * Architecture : boucle bare-metal sans RTOS, couplee a quelques interruptions
 * courtes (TIM4, TIM5, EXTI2/3, DMA2, USART). Les interruptions ne font que
 * couper les sorties ou memoriser un evenement ; toute decision logique est
 * prise de facon deterministe ici, dans l'ordre fixe des 11 services :
 *
 *    1. Evenements materiels (interruptions)     7. Liaison serie PC + TR IRM
 *    2. Entrees numeriques & conditions          8. Coeur de securite (etat, DAC)
 *    3. Bloc de mesures RF (ADC rapide DMA)      9. Controles d'integrite & pile
 *    4. Tick d'une milliseconde (dose)          10. Watchdogs (externe + IWDG)
 *    5. Surveillance externe (MCP3208)          11. Telemetrie vers le PC
 *    6. Mesure des alimentations (ADC1 MCU)
 */

#include "app.h"
#include "board.h"
#include "flow_monitor.h"
#include "integrity.h"
#include "wire.h"

#ifndef FW_ALLOW_BENCH
#define FW_ALLOW_BENCH 0
#endif

/* ============================================================================
 * 1. Cadences, budgets temps reel et constantes de boucle
 * ============================================================================ */

/* Un demi-tampon ADC rapide (500 us) doit etre traite en moins de 600 us. */
#define ADC_BLOCK_MAX_LATENCY_US     600u

/* Tick d'une milliseconde : periode, retard maximal et gate maximale plausible. */
#define TICK_PERIOD_US               1000u
#define TICK_MAX_DELAY_US            1500u
#define GATE_MAX_PER_TICK_US         1500u

/* ADC externe MCP3208 : 1 voie / ms -> 8 ms pour une serie complete. */
#define MONITOR_PERIOD_US            1000u
#define MONITOR_CHANNELS             8u

/* Mesure des 4 rails + V_DET_HI par le MCU : 1 Hz, jamais pendant un tir. */
#define RAILS_PERIOD_US              1000000u

/* Watchdog externe : 1 front toutes les 4 ms si mesures fraiches (< 1,5 ms). */
#define WATCHDOG_PERIOD_US           4000u
#define WATCHDOG_FRESH_MAX_US        1500u

/* Controles d'integrite memoire (garde de pile + CRC) : toutes les 10 ms. */
#define INTEGRITY_PERIOD_US          10000u

/* Telemetrie : statut a 10 Hz ; conditions <= 20 Hz ; rails/detect a 1 Hz. */
#define STATUS_PERIOD_US             100000u
#define CONDITIONS_MIN_INTERVAL_US   50000u
#define SLOW_REPORT_EVERY_N_STATUS   10u

/* Travail maximal par tour de boucle (garantit une latence bornee). */
#define UART_BYTES_PER_PASS          32u
#define TR_REPORTS_PER_PASS          4u
#define TR_REPORT_MIN_FREE_TX_BYTES  256u

/* ============================================================================
 * 2. Surveillance du deroulement (program flow) et etat de boucle
 * ============================================================================ */

enum {
    STAGE_INPUTS    = 1u << 0, /* Lecture des entrees numeriques          */
    STAGE_ADC       = 1u << 1, /* Traitement bloc ADC rapide              */
    STAGE_TICK      = 1u << 2, /* Tick d'une milliseconde                 */
    STAGE_MONITOR   = 1u << 3, /* Lecture d'une voie MCP3208              */
    STAGE_HOST      = 1u << 4, /* Service liaison serie PC                */
    STAGE_CORE      = 1u << 5, /* Evaluation de l'etat du coeur           */

    STAGES_REQUIRED = STAGE_INPUTS | STAGE_ADC | STAGE_TICK
                    | STAGE_MONITOR | STAGE_HOST | STAGE_CORE
};

static fw_core core;
static fw_app app;
static wire_parser parser;
static flow_monitor flow;

typedef struct {
    uint32_t last_tick_us;
    uint32_t last_monitor_us;
    uint32_t last_rails_us;
    uint32_t last_watchdog_us;
    uint32_t last_integrity_us;
    uint32_t last_status_us;
    uint32_t last_conditions_us;

    uint64_t last_gate_total_us;
    uint32_t last_gate_edges;

    uint16_t monitor_values[MONITOR_CHANNELS];
    unsigned monitor_channel;

    uint32_t last_condition_changes;
    uint32_t last_protocol_errors;
    unsigned status_count;
} loop_state;

static loop_state loop;

/* ============================================================================
 * 3. Adaptateurs de rappels pour `fw_app`
 * ============================================================================ */

static bool send_to_host(void *user, const uint8_t *data, unsigned length)
{
    (void)user;
    return board_uart_write(data, length);
}

static uint32_t read_clock(void *user)
{
    (void)user;
    return board_now_us();
}

static void set_shot_duration(void *user, uint32_t duration_us)
{
    (void)user;
    board_set_duration(duration_us);
}

static bool clear_hardware_faults(void *user)
{
    (void)user;
    return board_clear_kill();
}

static void set_pa_power(void *user, bool on)
{
    (void)user;
    board_pa_power(on);
}

/* ============================================================================
 * 4. Sequence de demarrage
 * ============================================================================ */

static void startup(void)
{
    /* La garde de pile est armee en tout premier, avant tout appel profond. */
    board_stack_guard_arm();

    if (!board_init()) {
        board_emergency(F_INTERNAL);
        for (;;) {
            /* Horloge ou IWDG impossible : sorties coupees, attente reset. */
        }
    }

    const fw_io io = { board_outputs, board_ranges, board_dac_start, board_dac_step, NULL };
    uint32_t now   = board_now_us();

    fw_init(&core, &fw_profile, &io, FW_ALLOW_BENCH != 0, now);
    app_init(&app, &core, send_to_host, read_clock, set_shot_duration, clear_hardware_faults, NULL);
    app_set_pa_power(&app, set_pa_power);
    wire_init(&parser, app_command, &app);
    flow_init(&flow, STAGES_REQUIRED);

    /* Redemarrage non commande (IWDG, reset logiciel...) -> defaut F_RESET a acquitter. */
    if (board_take_unexpected_reset()) {
        fw_fault(&core, F_RESET);
    }

    /* L'acquisition ADC rapide ne demarre qu'apres fw_init() pour eviter un faux overrun. */
    board_sampling_start();

    now = board_now_us();
    core.last_adc_us        = now;
    loop.last_tick_us       = now;
    loop.last_monitor_us    = now;
    loop.last_rails_us      = now;
    loop.last_watchdog_us   = now;
    loop.last_integrity_us  = now;
    loop.last_status_us     = now;
    loop.last_conditions_us = now;
}

/* ============================================================================
 * 5. Services de la boucle principale (1 a 11)
 * ============================================================================ */

/* Service 1 : aligne l'etat logiciel sur les coupures materielles (TIM5 / EXTI / DMA). */
static void service_hardware_events(void)
{
    if (board_deadline_stopped()) {
        fw_stop(&core);
    }

    const uint32_t faults = board_take_faults();
    if ((faults & ~core.faults) != 0u) {
        fw_fault(&core, faults);
    }
}

/* Service 2 : lit les entrees de securite et les recopies de CLEAR_N. */
static void service_inputs(void)
{
    fw_inputs(&core, board_inputs());
    fw_conditions(&core, board_conditions(), board_now_us());
    flow_checkpoint(&flow, STAGE_INPUTS);
}

/* Service 3 : integre un demi-tampon DMA (100 paires / 500 us) de l'ADC rapide. */
static void service_adc_block(void)
{
    unsigned half;
    const uint16_t *pairs;
    uint32_t stamp_us;

    if (board_adc_block(&half, &pairs, &stamp_us)) {
        const uint32_t latency_us = board_now_us() - stamp_us;
        if (latency_us > ADC_BLOCK_MAX_LATENCY_US) {
            fw_fault(&core, F_TIMING);
        }

        fw_sample_block(&core, pairs, FW_ADC_PAIRS_PER_BLOCK);
        core.last_adc_us = stamp_us;
        board_adc_done(half);
    }

    flow_checkpoint(&flow, STAGE_ADC);
}

/* Service 4 : tick d'une milliseconde (temps de GATE et comptabilisation de dose). */
static void service_millisecond_tick(void)
{
    const uint32_t now = board_now_us();

    if ((now - loop.last_tick_us) >= TICK_PERIOD_US) {
        if ((now - loop.last_tick_us) > TICK_MAX_DELAY_US) {
            fw_fault(&core, F_TIMING);
        }

        uint64_t gate_total_us;
        uint32_t gate_edges;
        board_gate_snapshot(&gate_total_us, &gate_edges);

        const uint64_t gate_delta_us = gate_total_us - loop.last_gate_total_us;
        if (gate_delta_us > GATE_MAX_PER_TICK_US) {
            fw_fault(&core, F_TIMING);
        }

        fw_tick_ms(&core, now, (uint32_t)gate_delta_us, gate_edges - loop.last_gate_edges);

        loop.last_gate_total_us = gate_total_us;
        loop.last_gate_edges    = gate_edges;
        loop.last_tick_us      += TICK_PERIOD_US;
    }

    flow_checkpoint(&flow, STAGE_TICK);
}

/* Service 5 : lit une voie MCP3208 par milliseconde ; verifie la serie toutes les 8 ms. */
static void service_adc_monitor(void)
{
    const uint32_t now = board_now_us();

    if ((now - loop.last_monitor_us) >= MONITOR_PERIOD_US) {
        loop.last_monitor_us = now;

        uint16_t *value = &loop.monitor_values[loop.monitor_channel];
        if (mcp3208_read(board_bus(), loop.monitor_channel, value)) {
            loop.monitor_channel++;
            if (loop.monitor_channel == MONITOR_CHANNELS) {
                fw_monitor(&core, loop.monitor_values, board_now_us());
                loop.monitor_channel = 0u;
            }
        } else {
            fw_fault(&core, F_DAC);
        }
    }

    flow_checkpoint(&flow, STAGE_MONITOR);
}

/* Service 6 : mesure MCU des 4 rails + V_DET_HI (1 Hz, uniquement hors tir). */
static void service_rails(void)
{
    const uint32_t now         = board_now_us();
    const bool shot_in_progress = (core.state == FW_FIRING) || core.output.out;

    if ((now - loop.last_rails_us) < RAILS_PERIOD_US || shot_in_progress) {
        return;
    }
    loop.last_rails_us = now;

    uint16_t rails[4];
    uint16_t detector_raw;
    uint16_t vref_raw;
    uint16_t vref_cal;

    if (board_rails_read(rails, &detector_raw, &vref_raw, &vref_cal)) {
        const uint32_t read_at = board_now_us();
        fw_rails(&core, rails, vref_raw, vref_cal, read_at);
        fw_vdet(&core, detector_raw, read_at);
    }
}

/* Service 7 : reception UART, rapports TR IRM (meilleur effort) et erreurs protocole. */
static void service_host_link(void)
{
    uint8_t byte;
    for (unsigned n = 0u; n < UART_BYTES_PER_PASS && board_uart_pop(&byte); n++) {
        wire_feed(&parser, byte, board_now_us());
    }

    uint32_t index;
    uint32_t stamp_us;
    uint32_t interval_us;
    for (unsigned n = 0u; n < TR_REPORTS_PER_PASS; n++) {
        if (board_uart_free() < TR_REPORT_MIN_FREE_TX_BYTES) {
            break;
        }
        if (!board_tr_pop(&index, &stamp_us, &interval_us)) {
            break;
        }

        uint32_t rejected;
        uint32_t dropped;
        board_tr_counts(&rejected, &dropped);
        app_tr(&app, index, stamp_us, interval_us, rejected, dropped);
    }

    if (parser.errors != loop.last_protocol_errors) {
        loop.last_protocol_errors = parser.errors;
        if (core.configured) {
            fw_fault(&core, F_PROTOCOL);
        }
    }

    flow_checkpoint(&flow, STAGE_HOST);
}

/* Service 8 : avance la programmation DAC, evalue le coeur et relit les sorties physiques. */
static void service_core(void)
{
    const uint32_t now = board_now_us();

    fw_dac_service(&core, now);
    fw_poll(&core, now);
    app_pa_poll(&app);

    if (!board_outputs_match(&core.output)) {
        if (board_deadline_stopped()) {
            fw_stop(&core);
        } else {
            fw_fault(&core, F_INTERNAL);
        }
    }

    flow_checkpoint(&flow, STAGE_CORE);
}

/* Service 9 : verifie la garde de pile et les CRC32 (donnees critiques + calibration). */
static void service_integrity(void)
{
    const uint32_t now = board_now_us();

    if ((now - loop.last_integrity_us) < INTEGRITY_PERIOD_US) {
        return;
    }
    loop.last_integrity_us = now;

    if (!board_stack_guard_ok()) {
        fw_fault(&core, F_STACK);
    }
    if (!fw_integrity_verify_critical(&core) || !fw_integrity_verify_calibration(&core)) {
        fw_fault(&core, F_INTEGRITY);
    }
}

/* Service 10 : sert le watchdog externe (toutes les 4 ms) si tout est sain et frais. */
static void service_watchdog(void)
{
    const uint32_t now = board_now_us();

    if ((now - loop.last_watchdog_us) < WATCHDOG_PERIOD_US) {
        return;
    }
    loop.last_watchdog_us = now;

    if (!flow_period_complete(&flow)) {
        fw_fault(&core, F_FLOW);
    }

    const bool measurements_fresh = ((now - core.last_adc_us) < WATCHDOG_FRESH_MAX_US)
                                 && ((now - loop.last_tick_us) < WATCHDOG_FRESH_MAX_US);
    if (!measurements_fresh) {
        return; /* Aucun watchdog servi : l'IWDG reinitialisera le MCU. */
    }

    const bool all_clear = (core.state != FW_FAULT) && (board_take_faults() == 0u);
    if (all_clear) {
        board_watchdog_service();
    } else {
        /* En defaut : seul l'IWDG tourne (le PC lit l'etat), le watchdog externe coupe l'ampli. */
        board_internal_watchdog_service();
    }
}

/* Service 11 : emet la telemetrie periodique (statut 10 Hz, conditions, rails/detect 1 Hz). */
static void service_telemetry(void)
{
    const uint32_t now = board_now_us();

    if (core.cond_changes != loop.last_condition_changes
        && (now - loop.last_conditions_us) >= CONDITIONS_MIN_INTERVAL_US) {
        app_conditions(&app);
        loop.last_conditions_us     = now;
        loop.last_condition_changes = core.cond_changes;
    }

    if ((now - loop.last_status_us) >= STATUS_PERIOD_US) {
        app_status(&app);
        app_conditions(&app);
        loop.last_conditions_us     = now;
        loop.last_condition_changes = core.cond_changes;
        loop.last_status_us         = now;

        loop.status_count++;
        if (loop.status_count >= SLOW_REPORT_EVERY_N_STATUS) {
            loop.status_count = 0u;
            app_rails(&app);
            app_detect(&app);
        }
    }
}

/* ============================================================================
 * 6. Point d'entree
 * ============================================================================ */

int main(void)
{
    startup();

    for (;;) {
        service_hardware_events();
        board_io_service();
        service_inputs();
        service_adc_block();
        service_millisecond_tick();
        service_adc_monitor();
        service_rails();
        service_host_link();
        service_core();
        service_integrity();
        service_watchdog();
        service_telemetry();
    }
}
