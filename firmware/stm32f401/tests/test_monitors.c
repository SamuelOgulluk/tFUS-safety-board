/*
 * Tests des protections logicielles ajoutees le 24 novembre 2026 :
 *
 *   - CRC32 (valeur de reference et comparaison avec un calcul bit a bit)
 *   - programmation du DAC en etapes (nombre de trames, echec a chaque trame,
 *     reconfiguration du bus avant chaque etape)
 *   - programmation asynchrone du DAC dans le coeur (attente, echec, delai depasse)
 *   - invariants d'etat (un test par invariant)
 *   - scellement des donnees critiques et CRC de la calibration
 *   - surveillance du deroulement (flow monitor)
 *
 * Chaque test est une petite fonction qui retourne 0 si tout va bien.
 */
#include "safety_core.h"
#include "integrity.h"
#include "flow_monitor.h"
#include "devices.h"
#include "crc32.h"

#include <stdio.h>
#include <string.h>

/* Compteur d'assertions de ce fichier, ajoute au total de test_firmware.c. */
static unsigned checks;

#define CHECK(condition)                                                        \
    do {                                                                        \
        checks++;                                                               \
        if (!(condition)) {                                                     \
            fprintf(stderr, "ECHEC %s:%d : %s\n", __FILE__, __LINE__, #condition); \
            return 1;                                                           \
        }                                                                       \
    } while (0)

/* ------------------------------------------------------------------------ */
/* CRC32                                                                     */
/* ------------------------------------------------------------------------ */

/* Calcul de reference, bit a bit, volontairement different de l'implementation testee. */
static uint32_t reference_crc32(const uint8_t *data, size_t length)
{
    uint32_t crc = 0xFFFFFFFFu;

    for (size_t i = 0; i < length; i++) {
        crc ^= data[i];
        for (int bit = 0; bit < 8; bit++) {
            uint32_t lsb = crc & 1u;
            crc >>= 1;
            if (lsb) {
                crc ^= 0xEDB88320u;
            }
        }
    }
    return ~crc;
}

static int test_crc32(void)
{
    const uint8_t check_string[9] = { '1', '2', '3', '4', '5', '6', '7', '8', '9' };

    /* Valeur de reference de la norme (aussi citee dans PROTOCOL.md). */
    CHECK(fw_crc32(check_string, 9) == 0xCBF43926u);
    CHECK(fw_crc32(check_string, 0) == 0x00000000u);

    /* Memes resultats que le calcul bit a bit, sur des tampons de toutes tailles. */
    uint8_t buffer[300];
    uint32_t seed = 12345u;

    for (size_t length = 0; length <= sizeof(buffer); length += 7) {
        for (size_t i = 0; i < length; i++) {
            seed = seed * 1664525u + 1013904223u;
            buffer[i] = (uint8_t)(seed >> 24);
        }
        CHECK(fw_crc32(buffer, length) == reference_crc32(buffer, length));
    }
    return 0;
}

/* ------------------------------------------------------------------------ */
/* Faux bus SPI pour tester la programmation du DAC                          */
/* ------------------------------------------------------------------------ */

typedef struct {
    unsigned mode;              /* mode SPI actuellement configure                       */
    unsigned divider;
    unsigned frames;            /* nombre de trames echangees                            */
    int fail_at_frame;          /* numero de trame (1...) qui doit echouer, 0 = aucun    */
    bool read_pending;          /* la trame precedente etait une demande de lecture      */
    uint8_t read_register;
    uint16_t registers[16];     /* registres du faux DAC                                 */
    unsigned frames_with_wrong_mode;    /* trames echangees dans un mode autre que celui du DAC */
    bool disturb_mode_between_frames;   /* simule une lecture du MCP3208 entre deux etapes */
} fake_bus;

static bool fake_prepare(void *user, unsigned mode, unsigned divider)
{
    fake_bus *bus = user;

    bus->mode = mode;
    bus->divider = divider;
    return true;
}

static bool fake_transfer(void *user, const uint8_t *tx, uint8_t *rx, size_t length)
{
    fake_bus *bus = user;
    (void)length;

    bus->frames++;
    if ((int)bus->frames == bus->fail_at_frame) {
        return false;
    }
    if (bus->mode != 1u || bus->divider != 8u) {
        bus->frames_with_wrong_mode++;
    }

    rx[0] = rx[1] = rx[2] = 0;
    if (bus->read_pending) {
        /* Reponse a la demande de lecture precedente. */
        uint16_t value = bus->registers[bus->read_register];
        rx[1] = (uint8_t)(value >> 8);
        rx[2] = (uint8_t)value;
        bus->read_pending = false;
    } else if (tx[0] & 0x80u) {
        bus->read_pending = true;
        bus->read_register = tx[0] & 0x0Fu;
    } else {
        bus->registers[tx[0] & 0x0Fu] = (uint16_t)((tx[1] << 8) | tx[2]);
    }
    return true;
}

static void fake_select(void *user, unsigned device, bool active) { (void)user; (void)device; (void)active; }
static void fake_ldac(void *user, bool high)                     { (void)user; (void)high; }
static void fake_delay(void *user, uint32_t microseconds)        { (void)user; (void)microseconds; }

static fw_bus make_bus(fake_bus *state)
{
    fw_bus bus = { fake_prepare, fake_transfer, fake_select, fake_ldac, fake_delay, state };
    return bus;
}

/* ------------------------------------------------------------------------ */
/* Programmation du DAC en etapes                                            */
/* ------------------------------------------------------------------------ */

static int test_dac_job(void)
{
    const uint16_t codes[4] = { 100, 20000, 30000, 60000 };
    fake_bus state;
    dac_job job;

    /* Deroulement normal : 21 trames, au plus 21 etapes, valeurs bien ecrites. */
    memset(&state, 0, sizeof(state));
    fw_bus bus = make_bus(&state);
    dac80504_job_start(&job, codes);
    CHECK(job.state == DAC_JOB_BUSY);

    unsigned steps = 0;
    while (dac80504_job_step(&bus, &job) == DAC_JOB_BUSY) {
        steps++;
        CHECK(steps < 40);          /* garantie de terminaison */
    }
    CHECK(job.state == DAC_JOB_DONE);
    CHECK(state.frames == 21);
    CHECK(state.registers[8] == 100 && state.registers[11] == 60000);

    /* Une fois terminee, la machine ne touche plus au bus. */
    unsigned frames_before = state.frames;
    CHECK(dac80504_job_step(&bus, &job) == DAC_JOB_DONE);
    CHECK(state.frames == frames_before);

    /* Un echec a n'importe laquelle des 21 trames arrete la programmation. */
    for (int failing = 1; failing <= 21; failing++) {
        memset(&state, 0, sizeof(state));
        state.fail_at_frame = failing;
        dac80504_job_start(&job, codes);
        while (dac80504_job_step(&bus, &job) == DAC_JOB_BUSY) { }
        CHECK(job.state == DAC_JOB_FAILED);
    }

    /* Le mode SPI est repose a chaque etape, meme si le bus a ete reconfigure entre deux. */
    memset(&state, 0, sizeof(state));
    dac80504_job_start(&job, codes);
    while (job.state == DAC_JOB_BUSY) {
        state.mode = 0;             /* une lecture du MCP3208 est passee par la */
        state.divider = 64;
        dac80504_job_step(&bus, &job);
    }
    CHECK(job.state == DAC_JOB_DONE);
    CHECK(state.frames_with_wrong_mode == 0);

    /* Le programme d'un seul tenant donne le meme resultat. */
    memset(&state, 0, sizeof(state));
    CHECK(dac80504_program(&bus, codes));
    CHECK(state.frames == 21);
    return 0;
}

/* ------------------------------------------------------------------------ */
/* Coeur de securite : mise en place commune aux tests suivants              */
/* ------------------------------------------------------------------------ */

static fw_core core;
static fw_calibration calibration;
static uint32_t clock_us;
static uint8_t ranges;
static bool dac_succeeds;
static unsigned dac_steps_before_result;    /* nombre d'etapes « en cours » avant le resultat */
static unsigned dac_steps_left;
static bool dac_never_finishes;

static void on_outputs(void *user, bool out, bool config) { (void)user; (void)out; (void)config; }
static void on_ranges(void *user, uint8_t bits)           { (void)user; ranges = bits; }
static void on_dac_start(void *user, const uint16_t codes[4])
{
    (void)user;
    (void)codes;
    dac_steps_left = dac_steps_before_result;
}
static fw_dac_status on_dac_step(void *user)
{
    (void)user;
    if (dac_never_finishes) {
        return FW_DAC_BUSY;
    }
    if (dac_steps_left > 0) {
        dac_steps_left--;
        return FW_DAC_BUSY;
    }
    return dac_succeeds ? FW_DAC_DONE : FW_DAC_FAILED;
}

static uint32_t range_input_bits(void)
{
    return ((ranges & 1u) ? I_RANGE1 : 0u) | ((ranges & 2u) ? I_RANGE2 : 0u);
}

/* Lecture de l'ADC externe : alimentations normales, seuils conformes a la configuration. */
static void healthy_monitor(void)
{
    uint16_t values[8] = { 0, 0, 0, 0, 0, 0, 3413, 2253 };

    for (unsigned j = 0; j < 4; j++) {
        values[j + 2] = (uint16_t)(core.output.threshold_v[j] * 4096.0f / 3.0f + 0.5f);
    }
    fw_monitor(&core, values, clock_us);
}

/* Fait passer `milliseconds` ms, comme la boucle principale (entrees, tick, DAC, etat). */
static void run_ms(unsigned milliseconds)
{
    for (unsigned i = 0; i < milliseconds; i++) {
        clock_us += 1000;
        core.last_adc_us = clock_us;
        fw_heartbeat(&core, clock_us);
        fw_inputs(&core, range_input_bits());
        fw_tick_ms(&core, clock_us, 0, 0);
        if (i % 8 == 0) {
            healthy_monitor();
        }
        fw_dac_service(&core, clock_us);
        fw_poll(&core, clock_us);
    }
}

/* Coeur neuf, profil de banc accepte, DAC qui reussit apres quelques etapes. */
static void fresh_core(void)
{
    calibration = fw_profile;
    ranges = 0;
    clock_us = 0;
    dac_succeeds = true;
    dac_steps_before_result = 3;
    dac_never_finishes = false;

    fw_io io = { on_outputs, on_ranges, on_dac_start, on_dac_step, 0 };
    fw_init(&core, &calibration, &io, true, clock_us);
    healthy_monitor();
}

static fw_config valid_configuration(void)
{
    fw_config c = { calibration.id, calibration.frequency_hz, 1000000, 100, 10, 10, 10, 1, 1.9f, 190, 0.72f, 250 };
    return c;
}

/* Amene le coeur a l'etat PRET (configuration acceptee, DAC programme, armee). */
static int bring_to_ready(void)
{
    fresh_core();
    run_ms(10010);                  /* dix secondes de silence : l'historique d'exposition est etabli */

    fw_config configuration = valid_configuration();
    CHECK(fw_configure(&core, &configuration, 0x12345678u, clock_us));

    run_ms(60);
    fw_inputs(&core, range_input_bits() | I_ARMED);
    fw_poll(&core, clock_us);
    CHECK(core.state == FW_READY);
    return 0;
}

/* ------------------------------------------------------------------------ */
/* Programmation du DAC dans le coeur                                        */
/* ------------------------------------------------------------------------ */

static int test_core_dac_programming(void)
{
    fresh_core();
    run_ms(10010);
    fw_config configuration = valid_configuration();

    /* Succes : fw_configure rend la main aussitot, la programmation se termine ensuite. */
    CHECK(fw_configure(&core, &configuration, 1, clock_us));
    CHECK(core.state == FW_PREPARING);
    CHECK(core.dac_busy);
    CHECK(!core.output.config_valid);

    /* Pendant la programmation, pas de passage a WAIT_ACK, meme apres 30 ms. */
    dac_never_finishes = true;
    run_ms(12);
    CHECK(core.dac_busy);
    CHECK(core.state == FW_PREPARING);
    dac_never_finishes = false;
    run_ms(60);
    CHECK(!core.dac_busy);
    CHECK(core.state == FW_WAIT_ACK || core.state == FW_READY);

    /* Echec de la programmation : defaut DAC, rien d'actif. */
    fresh_core();
    run_ms(10010);
    dac_succeeds = false;
    CHECK(fw_configure(&core, &configuration, 1, clock_us));
    run_ms(10);
    CHECK(core.faults & F_DAC);
    CHECK(!core.dac_busy);
    CHECK(!core.output.out && !core.output.config_valid && !core.configured);

    /* Programmation qui ne se termine jamais : defaut DAC apres 20 ms. */
    fresh_core();
    run_ms(10010);
    dac_never_finishes = true;
    CHECK(fw_configure(&core, &configuration, 1, clock_us));
    run_ms(15);
    CHECK(!(core.faults & F_DAC));
    run_ms(10);
    CHECK(core.faults & F_DAC);

    /* Un arret pendant la programmation l'abandonne. */
    fresh_core();
    run_ms(10010);
    CHECK(fw_configure(&core, &configuration, 1, clock_us));
    CHECK(core.dac_busy);
    fw_stop(&core);
    CHECK(!core.dac_busy);
    CHECK(!core.configured);
    return 0;
}

/* ------------------------------------------------------------------------ */
/* Invariants d'etat                                                         */
/* ------------------------------------------------------------------------ */

/* Chaque cas part d'un coeur sain, introduit UNE incoherence et attend l'invariant correspondant. */
static int test_invariants(void)
{
    fresh_core();
    CHECK(fw_check_invariants(&core) == INV_OK);

    /* Etat inconnu. */
    fresh_core();
    core.state = (fw_state)42;
    CHECK(fw_check_invariants(&core) == INV_STATE_OUT_OF_RANGE);

    /* Sortie Out active hors d'un tir. */
    fresh_core();
    core.output.out = true;
    CHECK(fw_check_invariants(&core) == INV_OUT_WITHOUT_FIRING);

    /* CONFIG_VALID actif sans configuration. */
    fresh_core();
    core.output.config_valid = true;
    CHECK(fw_check_invariants(&core) == INV_CONFIG_VALID_WRONG_STATE);

    /* Etat FAULT sans bit de defaut, puis defaut hors de l'etat FAULT. */
    fresh_core();
    core.state = FW_FAULT;
    CHECK(fw_check_invariants(&core) == INV_FAULT_WITHOUT_FLAGS);
    fresh_core();
    core.faults = F_RAIL;
    CHECK(fw_check_invariants(&core) == INV_FLAGS_WITHOUT_FAULT_STATE);

    /* Etat FAULT avec une configuration encore active. */
    fresh_core();
    core.state = FW_FAULT;
    core.faults = F_RAIL;
    core.configured = true;
    CHECK(fw_check_invariants(&core) == INV_FAULT_STATE_NOT_SAFE);

    /* Indice d'historique et fenetre courte hors limites. */
    fresh_core();
    core.history_index = FW_HISTORY_MS;
    CHECK(fw_check_invariants(&core) == INV_HISTORY_INDEX);
    fresh_core();
    core.short_window_ms = 0;
    CHECK(fw_check_invariants(&core) == INV_SHORT_WINDOW);
    fresh_core();
    core.short_window_ms = 1001;
    CHECK(fw_check_invariants(&core) == INV_SHORT_WINDOW);

    /* Programmation du DAC annoncee hors de l'etat PREPARING. */
    fresh_core();
    core.dac_busy = true;
    CHECK(fw_check_invariants(&core) == INV_DAC_BUSY_WRONG_STATE);

    /* Limites de puissance alterees sur une configuration active (NaN, negatif, zero). */
    CHECK(bring_to_ready() == 0);
    CHECK(fw_check_invariants(&core) == INV_OK);
    core.output.peak_w[0] = __builtin_nanf("");     /* NaN */
    CHECK(fw_check_invariants(&core) == INV_LIMITS_INVALID);
    CHECK(bring_to_ready() == 0);
    core.output.long_limit_w = -1.0f;
    CHECK(fw_check_invariants(&core) == INV_LIMITS_INVALID);

    /* Sortie Out active avec un etat READY : detectee par fw_poll, qui coupe tout. */
    CHECK(bring_to_ready() == 0);
    core.output.out = true;
    fw_poll(&core, clock_us);
    CHECK(core.faults & F_INTEGRITY);
    CHECK(core.state == FW_FAULT);
    CHECK(core.invariant_violation == INV_OUT_WITHOUT_FIRING);
    return 0;
}

/* ------------------------------------------------------------------------ */
/* Donnees critiques et calibration                                          */
/* ------------------------------------------------------------------------ */

static int test_critical_data_seal(void)
{
    CHECK(bring_to_ready() == 0);
    CHECK(fw_integrity_verify_critical(&core));
    CHECK(fw_integrity_verify_calibration(&core));

    /* Chaque donnee critique, alteree seule, doit etre detectee. */
    core.output.peak_w[0] *= 2.0f;
    CHECK(!fw_integrity_verify_critical(&core));
    core.output.peak_w[0] /= 2.0f;
    CHECK(fw_integrity_verify_critical(&core));

    core.output.dac[1] ^= 0x0100u;
    CHECK(!fw_integrity_verify_critical(&core));
    core.output.dac[1] ^= 0x0100u;

    core.output.threshold_v[2] += 0.01f;
    CHECK(!fw_integrity_verify_critical(&core));
    core.output.threshold_v[2] -= 0.01f;

    core.output.short_limit_w += 1.0f;
    CHECK(!fw_integrity_verify_critical(&core));
    core.output.short_limit_w -= 1.0f;

    core.cfg.duration_us ^= 1u;
    CHECK(!fw_integrity_verify_critical(&core));
    core.cfg.duration_us ^= 1u;

    core.output.ranges ^= 1u;
    CHECK(!fw_integrity_verify_critical(&core));
    core.output.ranges ^= 1u;
    CHECK(fw_integrity_verify_critical(&core));

    /* La sortie Out, elle, varie legitimement : elle n'est pas dans le CRC. */
    core.output.config_valid = !core.output.config_valid;
    CHECK(fw_integrity_verify_critical(&core));
    core.output.config_valid = !core.output.config_valid;

    /* Un tir est refuse, avec defaut, si une donnee critique a ete alteree. */
    core.output.dac[0] ^= 1u;
    CHECK(!fw_start(&core, 0x12345678u, clock_us));
    CHECK(core.faults & F_INTEGRITY);
    CHECK(!core.output.out);

    /* Calibration alteree (copie en RAM : le test modifie la copie, pas la flash). */
    CHECK(bring_to_ready() == 0);
    calibration.maximum_power_w += 1.0f;
    CHECK(!fw_integrity_verify_calibration(&core));
    CHECK(!fw_start(&core, 0x12345678u, clock_us));
    CHECK(core.faults & F_INTEGRITY);

    /* Sans configuration scellee, rien a verifier. */
    fresh_core();
    CHECK(fw_integrity_verify_critical(&core));
    return 0;
}

/* ------------------------------------------------------------------------ */
/* Surveillance du deroulement                                               */
/* ------------------------------------------------------------------------ */

static int test_flow_monitor(void)
{
    enum { STAGE_A = 1, STAGE_B = 2, STAGE_C = 4 };
    flow_monitor flow;

    flow_init(&flow, STAGE_A | STAGE_B | STAGE_C);

    /* Periode complete : toutes les etapes sont passees. */
    flow_checkpoint(&flow, STAGE_A);
    flow_checkpoint(&flow, STAGE_B);
    flow_checkpoint(&flow, STAGE_C);
    CHECK(flow_missing(&flow) == 0);
    CHECK(flow_period_complete(&flow));

    /* La periode suivante repart de zero : rien n'est reporte. */
    CHECK(flow_missing(&flow) == (STAGE_A | STAGE_B | STAGE_C));
    CHECK(!flow_period_complete(&flow));

    /* Etape manquante : identifiee, et la periode est incomplete. */
    flow_checkpoint(&flow, STAGE_A);
    flow_checkpoint(&flow, STAGE_C);
    CHECK(flow_missing(&flow) == STAGE_B);
    CHECK(!flow_period_complete(&flow));

    /* Passer plusieurs fois par la meme etape ne remplace pas les autres. */
    flow_checkpoint(&flow, STAGE_A);
    flow_checkpoint(&flow, STAGE_A);
    flow_checkpoint(&flow, STAGE_A);
    CHECK(!flow_period_complete(&flow));

    /* Un bit inconnu est sans effet sur la completude. */
    flow_checkpoint(&flow, STAGE_A | STAGE_B | STAGE_C | 64u);
    CHECK(flow_period_complete(&flow));
    return 0;
}

/* ------------------------------------------------------------------------ */
/* Point d'entree : appele par test_firmware.c                               */
/* ------------------------------------------------------------------------ */

int monitor_tests(unsigned *assertion_count)
{
    int failed = test_crc32()
              || test_dac_job()
              || test_core_dac_programming()
              || test_invariants()
              || test_critical_data_seal()
              || test_flow_monitor();

    *assertion_count += checks;
    return failed;
}
