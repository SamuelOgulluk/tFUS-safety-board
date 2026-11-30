/*
 * Boucle principale du firmware de la carte de securite.
 *
 * Architecture : une boucle sans fin (pas de systeme d'exploitation temps reel) et
 * quelques interruptions courtes. Les interruptions ne font que couper les sorties
 * ou memoriser un evenement ; toute decision est prise ici, dans la boucle.
 *
 * Chaque tour de boucle enchaine des « services », chacun court et sans attente
 * longue. L'ordre ci-dessous est important : il va de l'acquisition des entrees
 * vers les decisions, puis vers les sorties et la telemetrie.
 *
 *    1. evenements materiels (interruptions)     7. liaison avec le PC
 *    2. entrees de la carte                      8. coeur de securite (etat, DAC, sorties)
 *    3. bloc de mesures RF de l'ADC rapide       9. controles d'integrite
 *    4. tick d'une milliseconde                 10. watchdog
 *    5. surveillance par l'ADC externe          11. telemetrie vers le PC
 *    6. mesure des alimentations
 */
#include "board.h"
#include "app.h"
#include "wire.h"
#include "flow_monitor.h"
#include "integrity.h"

#ifndef FW_ALLOW_BENCH
#define FW_ALLOW_BENCH 0
#endif

/* ------------------------------------------------------------------------ */
/* Durees et limites (microsecondes sauf indication contraire)               */
/* ------------------------------------------------------------------------ */

/* Un bloc de l'ADC rapide doit etre traite moins de 600 us apres sa fin (budget normal : 500 us). */
#define ADC_BLOCK_MAX_LATENCY_US      600u

/* Tick d'une milliseconde : periode, retard tolerable, et temps de GATE maximal plausible par tick. */
#define TICK_PERIOD_US               1000u
#define TICK_MAX_DELAY_US            1500u
#define GATE_MAX_PER_TICK_US         1500u

/* Une voie de l'ADC externe est lue par milliseconde ; les huit voies forment une serie complete. */
#define MONITOR_PERIOD_US            1000u
#define MONITOR_CHANNELS                8u

/* Alimentations : une lecture par seconde, jamais pendant un tir. */
#define RAILS_PERIOD_US           1000000u

/* Watchdog externe : un front toutes les 4 ms, si les mesures sont fraiches (moins de 1,5 ms). */
#define WATCHDOG_PERIOD_US           4000u
#define WATCHDOG_FRESH_MAX_US        1500u

/* Controles d'integrite : toutes les 10 ms. */
#define INTEGRITY_PERIOD_US         10000u

/* Telemetrie : statut a 10 Hz ; conditions au plus toutes les 50 ms si l'une change. */
#define STATUS_PERIOD_US           100000u
#define CONDITIONS_MIN_INTERVAL_US  50000u
#define SLOW_REPORT_EVERY_N_STATUS     10u     /* rails et seuil de detection : 1 Hz */

/* Travail maximal par tour de boucle, pour que chaque tour reste court. */
#define UART_BYTES_PER_PASS            32u
#define TR_REPORTS_PER_PASS             4u
#define TR_REPORT_MIN_FREE_TX_BYTES   256u     /* sans cette place, on n'emet pas de rapport TR */

/* ------------------------------------------------------------------------ */
/* Surveillance du deroulement : une etape = un bit                          */
/* ------------------------------------------------------------------------ */

enum {
    STAGE_INPUTS  = 1u << 0,    /* lecture des entrees                         */
    STAGE_ADC     = 1u << 1,    /* traitement d'un bloc de l'ADC rapide        */
    STAGE_TICK    = 1u << 2,    /* tick d'une milliseconde                     */
    STAGE_MONITOR = 1u << 3,    /* lecture d'une voie de l'ADC externe         */
    STAGE_HOST    = 1u << 4,    /* service de la liaison avec le PC            */
    STAGE_CORE    = 1u << 5,    /* evaluation de l'etat par le coeur           */

    STAGES_REQUIRED = STAGE_INPUTS | STAGE_ADC | STAGE_TICK | STAGE_MONITOR | STAGE_HOST | STAGE_CORE
};

/* ------------------------------------------------------------------------ */
/* Etat du programme                                                         */
/* ------------------------------------------------------------------------ */

static fw_core core;
static fw_app app;
static wire_parser parser;
static flow_monitor flow;

/* Echeances et memoires de la boucle. */
typedef struct {
    uint32_t last_tick_us;
    uint32_t last_monitor_us;
    uint32_t last_rails_us;
    uint32_t last_watchdog_us;
    uint32_t last_integrity_us;
    uint32_t last_status_us;
    uint32_t last_conditions_us;

    uint64_t last_gate_total_us;        /* temps de GATE cumule au dernier tick         */
    uint32_t last_gate_edges;           /* fronts de GATE cumules au dernier tick       */

    uint16_t monitor_values[MONITOR_CHANNELS];
    unsigned monitor_channel;           /* prochaine voie a lire                        */

    uint32_t last_condition_changes;    /* pour emettre CONDITIONS quand l'une change   */
    uint32_t last_protocol_errors;      /* pour detecter une nouvelle erreur de trame   */
    unsigned status_count;              /* compte les statuts emis (rapports lents)     */
} loop_state;

static loop_state loop;

/* ------------------------------------------------------------------------ */
/* Fonctions de rappel pour l'application (liaison avec le PC)               */
/* ------------------------------------------------------------------------ */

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

/* ------------------------------------------------------------------------ */
/* Demarrage                                                                 */
/* ------------------------------------------------------------------------ */

static void startup(void)
{
    /* La garde de pile est posee en tout premier : elle doit exister avant tout appel profond. */
    board_stack_guard_arm();

    if (!board_init()) {
        board_emergency(F_INTERNAL);
        for (;;) {
            /* Initialisation impossible (horloge) : sorties coupees, on attend le watchdog. */
        }
    }

    const fw_io io = { board_outputs, board_ranges, board_dac_start, board_dac_step, 0 };
    uint32_t now = board_now_us();

    fw_init(&core, &fw_profile, &io, FW_ALLOW_BENCH != 0, now);

    app_init(&app, &core, send_to_host, read_clock, set_shot_duration, clear_hardware_faults, 0);
    app_set_pa_power(&app, set_pa_power);
    wire_init(&parser, app_command, &app);
    flow_init(&flow, STAGES_REQUIRED);

    /*
     * Redemarrage non commande (le watchdog a coupe un programme bloque, par
     * exemple) : on demarre en defaut. L'operateur doit acquitter par CLEAR avant
     * toute nouvelle configuration.
     */
    if (board_take_unexpected_reset()) {
        fw_fault(&core, F_RESET);
    }

    /*
     * L'acquisition de l'ADC rapide ne demarre qu'ici, une fois l'initialisation
     * terminee : fw_init() dure plusieurs millisecondes, et un bloc non consomme a
     * temps serait compte comme un depassement.
     */
    board_sampling_start();

    now = board_now_us();
    core.last_adc_us = now;
    loop.last_tick_us       = now;
    loop.last_monitor_us    = now;
    loop.last_rails_us      = now;
    loop.last_watchdog_us   = now;
    loop.last_integrity_us  = now;
    loop.last_status_us     = now;
    loop.last_conditions_us = now;
}

/* ------------------------------------------------------------------------ */
/* Service 1 : evenements materiels                                          */
/* ------------------------------------------------------------------------ */

/*
 * Les interruptions ont deja coupe les sorties si necessaire. Ici, on aligne l'etat
 * logiciel sur ce qui s'est passe : fin de tir par echeance, ou defaut materiel.
 */
static void service_hardware_events(void)
{
    if (board_deadline_stopped()) {
        fw_stop(&core);
    }

    uint32_t faults = board_take_faults();
    if (faults & ~core.faults) {
        fw_fault(&core, faults);
    }
}

/* ------------------------------------------------------------------------ */
/* Service 2 : entrees de la carte                                           */
/* ------------------------------------------------------------------------ */

static void service_inputs(void)
{
    fw_inputs(&core, board_inputs());
    fw_conditions(&core, board_conditions(), board_now_us());

    flow_checkpoint(&flow, STAGE_INPUTS);
}

/* ------------------------------------------------------------------------ */
/* Service 3 : bloc de mesures RF (ADC rapide)                               */
/* ------------------------------------------------------------------------ */

/*
 * Le DMA remplit deux demi-tampons de 100 paires (500 us chacun). Quand un demi-tampon
 * est plein, on integre ses 100 paires, puis on le rend au DMA.
 */
static void service_adc_block(void)
{
    unsigned half;
    const uint16_t *pairs;
    uint32_t stamp_us;

    if (board_adc_block(&half, &pairs, &stamp_us)) {
        /* Le DMA a pu interrompre apres la lecture de l'horloge : on la relit. */
        uint32_t latency_us = board_now_us() - stamp_us;

        if (latency_us > ADC_BLOCK_MAX_LATENCY_US) {
            fw_fault(&core, F_TIMING);
        }

        fw_sample_block(&core, pairs, FW_ADC_PAIRS_PER_BLOCK);
        core.last_adc_us = stamp_us;
        board_adc_done(half);
    }

    /* Le point de passage est franchi a chaque passage ; la fraicheur est controlee par fw_poll(). */
    flow_checkpoint(&flow, STAGE_ADC);
}

/* ------------------------------------------------------------------------ */
/* Service 4 : tick d'une milliseconde                                       */
/* ------------------------------------------------------------------------ */

/* Releve le temps de GATE ecoule depuis le dernier tick, et verifie qu'il est plausible. */
static void service_millisecond_tick(void)
{
    uint32_t now = board_now_us();

    if (now - loop.last_tick_us >= TICK_PERIOD_US) {
        if (now - loop.last_tick_us > TICK_MAX_DELAY_US) {
            fw_fault(&core, F_TIMING);      /* la boucle a pris du retard */
        }

        uint64_t gate_total_us;
        uint32_t gate_edges;
        board_gate_snapshot(&gate_total_us, &gate_edges);

        uint64_t gate_delta_us = gate_total_us - loop.last_gate_total_us;
        if (gate_delta_us > GATE_MAX_PER_TICK_US) {
            fw_fault(&core, F_TIMING);      /* plus de temps de GATE que de temps ecoule */
        }

        fw_tick_ms(&core, now, (uint32_t)gate_delta_us, gate_edges - loop.last_gate_edges);

        loop.last_gate_total_us = gate_total_us;
        loop.last_gate_edges    = gate_edges;
        loop.last_tick_us      += TICK_PERIOD_US;
    }

    flow_checkpoint(&flow, STAGE_TICK);
}

/* ------------------------------------------------------------------------ */
/* Service 5 : surveillance par l'ADC externe (MCP3208)                      */
/* ------------------------------------------------------------------------ */

/*
 * Une seule voie par passage : on ne bloque jamais sur une serie complete de huit
 * voies. Quand les huit sont lues, le coeur les verifie.
 */
static void service_adc_monitor(void)
{
    uint32_t now = board_now_us();

    if (now - loop.last_monitor_us >= MONITOR_PERIOD_US) {
        loop.last_monitor_us = now;

        uint16_t *value = &loop.monitor_values[loop.monitor_channel];

        if (mcp3208_read(board_bus(), loop.monitor_channel, value)) {
            loop.monitor_channel++;
            if (loop.monitor_channel == MONITOR_CHANNELS) {
                fw_monitor(&core, loop.monitor_values, board_now_us());
                loop.monitor_channel = 0;
            }
        } else {
            fw_fault(&core, F_DAC);         /* le bus SPI ne repond pas */
        }
    }

    flow_checkpoint(&flow, STAGE_MONITOR);
}

/* ------------------------------------------------------------------------ */
/* Service 6 : mesure des alimentations par le MCU                           */
/* ------------------------------------------------------------------------ */

/* Independante des regulateurs de la carte. Bloque environ 100 us : jamais pendant un tir. */
static void service_rails(void)
{
    uint32_t now = board_now_us();
    bool shot_in_progress = (core.state == FW_FIRING) || core.output.out;

    if (now - loop.last_rails_us < RAILS_PERIOD_US || shot_in_progress) {
        return;
    }
    loop.last_rails_us = now;

    uint16_t rails[4];
    uint16_t detector_raw, vref_raw, vref_cal;

    if (board_rails_read(rails, &detector_raw, &vref_raw, &vref_cal)) {
        uint32_t read_at = board_now_us();

        fw_rails(&core, rails, vref_raw, vref_cal, read_at);
        fw_vdet(&core, detector_raw, read_at);
    }
}

/* ------------------------------------------------------------------------ */
/* Service 7 : liaison avec le PC                                            */
/* ------------------------------------------------------------------------ */

/* Octets recus : passes au decodeur de trames, par petits paquets. */
static void service_host_bytes(void)
{
    uint8_t byte;

    for (unsigned n = 0; n < UART_BYTES_PER_PASS && board_uart_pop(&byte); n++) {
        wire_feed(&parser, byte, board_now_us());
    }
}

/*
 * Rapports du declencheur IRM (TR). Information de surveillance seulement : on ne
 * les emet que s'il reste de la place dans le tampon d'emission, pour qu'une rafale
 * de TR ne prive jamais le statut de sa place. Les rapports non emis sont comptes.
 */
static void service_tr_reports(void)
{
    uint32_t index, stamp_us, interval_us;

    for (unsigned n = 0; n < TR_REPORTS_PER_PASS; n++) {
        if (board_uart_free() < TR_REPORT_MIN_FREE_TX_BYTES) {
            break;
        }
        if (!board_tr_pop(&index, &stamp_us, &interval_us)) {
            break;
        }

        uint32_t rejected, dropped;
        board_tr_counts(&rejected, &dropped);
        app_tr(&app, index, stamp_us, interval_us, rejected, dropped);
    }
}

/* Une trame invalide pendant une configuration active est un defaut de protocole. */
static void service_protocol_errors(void)
{
    if (parser.errors != loop.last_protocol_errors) {
        loop.last_protocol_errors = parser.errors;

        if (core.configured) {
            fw_fault(&core, F_PROTOCOL);
        }
    }
}

static void service_host_link(void)
{
    service_host_bytes();
    service_tr_reports();
    service_protocol_errors();

    flow_checkpoint(&flow, STAGE_HOST);
}

/* ------------------------------------------------------------------------ */
/* Service 8 : coeur de securite                                             */
/* ------------------------------------------------------------------------ */

static void service_core(void)
{
    uint32_t now = board_now_us();

    fw_dac_service(&core, now);     /* une etape de programmation des seuils, s'il y en a une en cours */
    fw_poll(&core, now);            /* transitions d'etat, delais, perte du PC, invariants */
    app_pa_poll(&app);              /* retire la demande d'alimentation de l'ampli en cas de defaut grave */

    /* Relecture des sorties physiques : elles doivent correspondre a ce que le coeur a decide. */
    if (!board_outputs_match(&core.output)) {
        if (board_deadline_stopped()) {
            fw_stop(&core);         /* difference due a la fin de tir : normal */
        } else {
            fw_fault(&core, F_INTERNAL);
        }
    }

    flow_checkpoint(&flow, STAGE_CORE);
}

/* ------------------------------------------------------------------------ */
/* Service 9 : controles d'integrite                                         */
/* ------------------------------------------------------------------------ */

static void service_integrity(void)
{
    uint32_t now = board_now_us();

    if (now - loop.last_integrity_us < INTEGRITY_PERIOD_US) {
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

/* ------------------------------------------------------------------------ */
/* Service 10 : watchdog                                                     */
/* ------------------------------------------------------------------------ */

/*
 * Le watchdog externe recoit un front descendant toutes les 4 ms, UNIQUEMENT si
 *   - le deroulement est complet : toutes les etapes obligatoires ont ete franchies,
 *   - les mesures sont fraiches,
 *   - aucun defaut n'est verrouille.
 * Aucune interruption ne peut le maintenir en vie a la place de la boucle.
 *
 * En defaut, seul le watchdog interne (IWDG) est servi : la carte reste allumee et
 * affiche son defaut, mais le watchdog externe, lui, coupe l'amplificateur.
 */
static void service_watchdog(void)
{
    uint32_t now = board_now_us();

    if (now - loop.last_watchdog_us < WATCHDOG_PERIOD_US) {
        return;
    }
    loop.last_watchdog_us = now;

    /* Deroulement : chaque etape obligatoire est-elle passee depuis la derniere echeance ? */
    if (!flow_period_complete(&flow)) {
        fw_fault(&core, F_FLOW);
    }

    /* Mesures fraiches : ADC rapide et tick d'une milliseconde recents. */
    bool measurements_fresh = (now - core.last_adc_us  < WATCHDOG_FRESH_MAX_US)
                           && (now - loop.last_tick_us < WATCHDOG_FRESH_MAX_US);

    if (!measurements_fresh) {
        return;     /* aucun watchdog servi : l'IWDG finira par reinitialiser le MCU */
    }

    bool all_clear = (core.state != FW_FAULT) && (board_take_faults() == 0);

    if (all_clear) {
        board_watchdog_service();           /* front sur le watchdog externe, et service de l'IWDG */
    } else {
        board_internal_watchdog_service();  /* defaut : seul l'IWDG est servi */
    }
}

/* ------------------------------------------------------------------------ */
/* Service 11 : telemetrie                                                   */
/* ------------------------------------------------------------------------ */

static void service_telemetry(void)
{
    uint32_t now = board_now_us();

    /* Une condition a change : message immediat, mais au plus un toutes les 50 ms (liaison lente). */
    if (core.cond_changes != loop.last_condition_changes
        && now - loop.last_conditions_us >= CONDITIONS_MIN_INTERVAL_US) {
        app_conditions(&app);
        loop.last_conditions_us      = now;
        loop.last_condition_changes  = core.cond_changes;
    }

    if (now - loop.last_status_us >= STATUS_PERIOD_US) {
        app_status(&app);
        app_conditions(&app);
        loop.last_conditions_us     = now;
        loop.last_condition_changes = core.cond_changes;
        loop.last_status_us         = now;

        /* Alimentations et seuil de detection : une fois sur dix, soit 1 Hz. */
        loop.status_count++;
        if (loop.status_count >= SLOW_REPORT_EVERY_N_STATUS) {
            loop.status_count = 0;
            app_rails(&app);
            app_detect(&app);
        }
    }
}

/* ------------------------------------------------------------------------ */
/* Programme principal                                                       */
/* ------------------------------------------------------------------------ */

int main(void)
{
    startup();

    for (;;) {
        service_hardware_events();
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
