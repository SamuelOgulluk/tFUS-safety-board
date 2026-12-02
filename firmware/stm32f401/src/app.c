/*
 * Couche applicative : gestion de session, commandes et telemetrie (`app.h`).
 */

#include "app.h"

#include "fw_memory.h"

/* ============================================================================
 * 1. Assertions de compilation et constantes de format binaire
 * ============================================================================ */

_Static_assert(sizeof(float) == 4, "IEEE-754 binary32 required");
_Static_assert(sizeof(fw_config) == 48, "Protocol v1 configuration size");

#define APP_PROTOCOL_VERSION       1u
#define APP_STATUS_OK              0u
#define APP_STATUS_ERROR           1u

/* Tailles exactes des charges utiles (voir PROTOCOL.md) */
#define APP_REPLY_PAYLOAD_SIZE     20u
#define APP_STATUS_PAYLOAD_SIZE    96u
#define APP_RAILS_PAYLOAD_SIZE     28u
#define APP_DETECT_PAYLOAD_SIZE    12u
#define APP_COND_PAYLOAD_SIZE      12u
#define APP_TR_PAYLOAD_SIZE        20u
#define APP_START_PAYLOAD_SIZE     4u
#define APP_PA_POWER_PAYLOAD_SIZE  1u

/* Offsets dans MSG_STATUS (96 octets) */
#define STATUS_OFF_VERSION         0u
#define STATUS_OFF_STATE           4u
#define STATUS_OFF_FAULTS          8u
#define STATUS_OFF_CAL_ID          12u
#define STATUS_OFF_CAL_FLAGS       16u
#define STATUS_OFF_CAL_VALID       20u
#define STATUS_OFF_UPTIME_US       24u
#define STATUS_OFF_INPUTS          28u
#define STATUS_OFF_RANGES          32u
#define STATUS_OFF_DIGEST          36u
#define STATUS_OFF_MEASURED_W      40u
#define STATUS_OFF_MEAN_W          48u
#define STATUS_OFF_PEAK_W          56u
#define STATUS_OFF_MONITOR         64u
#define STATUS_OFF_ADC_AGE_US      80u
#define STATUS_OFF_MON_AGE_US      84u
#define STATUS_OFF_HISTORY_TICKS   88u
#define STATUS_OFF_CONFIGURED      92u

/* Conversions et masques */
#define MV_PER_VOLT                1000.0f
#define APP_PA_CUTOFF_FAULTS       (F_STOP | F_HOST_LOST | F_RF_STUCK)

/* ============================================================================
 * 2. Fonctions auxiliaires d'encodage et de pilotage PA
 * ============================================================================ */

/* Envoie une trame critique : un echec d'emission declenche `F_UART`. */
static void send_critical(fw_app *app, uint8_t type, const uint8_t *payload, uint16_t length)
{
    uint8_t frame[WIRE_MAX_FRAME];
    const size_t frame_len = wire_encode(frame, sizeof(frame), type,
                                         ++app->tx_sequence, app->session,
                                         payload, length);
    if (frame_len == 0u || !app->send(app->user, frame, (unsigned)frame_len)) {
        fw_fault(app->core, F_UART);
    }
}

/* Envoie une trame diagnostique meilleur effort (perdue sans defaut si TX plein). */
static void send_best_effort(fw_app *app, uint8_t type, const uint8_t *payload, uint16_t length)
{
    uint8_t frame[WIRE_MAX_FRAME];
    const size_t frame_len = wire_encode(frame, sizeof(frame), type,
                                         ++app->tx_sequence, app->session,
                                         payload, length);
    if (frame_len > 0u) {
        (void)app->send(app->user, frame, (unsigned)frame_len);
    }
}

/* Reponse standard MSG_ACK ou MSG_ERROR (20 octets). */
static void send_reply(fw_app *app, uint8_t cmd, bool ok)
{
    uint8_t payload[APP_REPLY_PAYLOAD_SIZE];

    wire_put32(payload + 0u,  cmd);
    wire_put32(payload + 4u,  ok ? APP_STATUS_OK : APP_STATUS_ERROR);
    wire_put32(payload + 8u,  app->core->config_digest);
    wire_put32(payload + 12u, app->core->state);
    wire_put32(payload + 16u, app->core->faults);

    send_critical(app, ok ? MSG_ACK : MSG_ERROR, payload, sizeof(payload));
}

/* Rejette une commande mal formee ; leve F_PROTOCOL si une config est active. */
static void reject_command(fw_app *app, uint8_t cmd)
{
    if (app->core->configured) {
        fw_fault(app->core, F_PROTOCOL);
    }
    send_reply(app, cmd, false);
}

/* Ecrit un uint16_t en little-endian. */
static void put_u16_le(uint8_t *dst, uint16_t value)
{
    dst[0] = (uint8_t)(value & 0xFFu);
    dst[1] = (uint8_t)(value >> 8);
}

/* Arrondit une tension positive [V] en millivolts non signes [mV]. */
static uint32_t volts_to_u32_mv(float volts)
{
    return (uint32_t)((volts * MV_PER_VOLT) + 0.5f);
}

/* Arrondit une tension signee [V] en millivolts signes [mV] (stockes en u32). */
static uint32_t volts_to_i32_mv_bits(float volts)
{
    const float mv = volts * MV_PER_VOLT;
    const int32_t rounded = (int32_t)((mv >= 0.0f) ? (mv + 0.5f) : (mv - 0.5f));
    return (uint32_t)rounded;
}

/* Vrai si le contacteur secteur PA est ferme depuis au moins FW_PA_SETTLE_US. */
static bool pa_is_ready(const fw_app *app, uint32_t now_us)
{
    return app->pa_req && ((uint32_t)(now_us - app->pa_on_us) >= FW_PA_SETTLE_US);
}

/* Pilote le contacteur secteur PA et memorise son instant de fermeture. */
static void pa_set(fw_app *app, bool on)
{
    if (on && !app->pa_req) {
        app->pa_on_us = app->now(app->user);
    }
    app->pa_req = on;
    if (app->pa_power != NULL) {
        app->pa_power(app->user, on);
    }
}

/* ============================================================================
 * 3. Initialisation et gestion du contacteur amplificateur
 * ============================================================================ */

void app_init(fw_app *app, fw_core *core,
              bool (*send)(void *user, const uint8_t *data, unsigned length),
              uint32_t (*now)(void *user),
              void (*duration)(void *user, uint32_t duration_us),
              bool (*clear_kill)(void *user),
              void *user)
{
    memset(app, 0, sizeof(*app));
    app->core       = core;
    app->send       = send;
    app->now        = now;
    app->duration   = duration;
    app->clear_kill = clear_kill;
    app->user       = user;
}

void app_set_pa_power(fw_app *app, void (*pa_power)(void *user, bool on))
{
    app->pa_power = pa_power;
    app->pa_req   = false;
    if (pa_power != NULL) {
        pa_power(app->user, false);
    }
}

void app_pa_poll(fw_app *app)
{
    /* Ouvre le contacteur secteur sur defaut grave (RF deja coupee par gate/SHUTDOWN). */
    if (app->pa_req && ((app->core->faults & APP_PA_CUTOFF_FAULTS) != 0u)) {
        pa_set(app, false);
    }
}

/* ============================================================================
 * 4. Emission des messages de telemetrie
 * ============================================================================ */

void app_status(fw_app *app)
{
    uint8_t payload[APP_STATUS_PAYLOAD_SIZE] = { 0 };
    fw_core *core       = app->core;
    const uint32_t now  = app->now(app->user);
    const uint32_t inputs_with_pa = core->inputs
                                  | (app->pa_req ? I_PA_REQ : 0u)
                                  | (pa_is_ready(app, now) ? I_PA_READY : 0u);

    wire_put32(payload + STATUS_OFF_VERSION,       APP_PROTOCOL_VERSION);
    wire_put32(payload + STATUS_OFF_STATE,         core->state);
    wire_put32(payload + STATUS_OFF_FAULTS,        core->faults);
    wire_put32(payload + STATUS_OFF_CAL_ID,        core->cal->id);
    wire_put32(payload + STATUS_OFF_CAL_FLAGS,     core->cal->flags);
    wire_put32(payload + STATUS_OFF_CAL_VALID,     core->profile_valid ? 1u : 0u);
    wire_put32(payload + STATUS_OFF_UPTIME_US,     now);
    wire_put32(payload + STATUS_OFF_INPUTS,        inputs_with_pa);
    wire_put32(payload + STATUS_OFF_RANGES,        core->output.ranges);
    wire_put32(payload + STATUS_OFF_DIGEST,        core->config_digest);

    memcpy(payload + STATUS_OFF_MEASURED_W, core->measured_w,    sizeof(core->measured_w));
    memcpy(payload + STATUS_OFF_MEAN_W,     core->last_mean_w,   sizeof(core->last_mean_w));
    memcpy(payload + STATUS_OFF_PEAK_W,     core->output.peak_w, sizeof(core->output.peak_w));

    for (unsigned ch = 0u; ch < 8u; ch++) {
        put_u16_le(payload + STATUS_OFF_MONITOR + (2u * ch), core->monitor[ch]);
    }

    wire_put32(payload + STATUS_OFF_ADC_AGE_US,    now - core->last_adc_us);
    wire_put32(payload + STATUS_OFF_MON_AGE_US,    now - core->last_monitor_us);
    wire_put32(payload + STATUS_OFF_HISTORY_TICKS, core->history_ticks);
    wire_put32(payload + STATUS_OFF_CONFIGURED,    core->configured ? 1u : 0u);

    send_critical(app, MSG_STATUS, payload, sizeof(payload));
}

void app_rails(fw_app *app)
{
    const fw_core *core = app->core;
    if (!core->rails_seen) {
        return;
    }

    /* Format (28 octets) : rails_bad, VDDA [mV], 4 rails [mV], age [us]. */
    uint8_t payload[APP_RAILS_PAYLOAD_SIZE];
    const uint32_t now = app->now(app->user);

    wire_put32(payload + 0u, core->rails_bad);
    wire_put32(payload + 4u, volts_to_u32_mv(core->rails_vdda));
    for (unsigned j = 0u; j < 4u; j++) {
        wire_put32(payload + 8u + (4u * j), volts_to_u32_mv(core->rails_v[j]));
    }
    wire_put32(payload + 24u, now - core->last_rails_us);

    send_best_effort(app, MSG_RAILS, payload, sizeof(payload));
}

void app_detect(fw_app *app)
{
    const fw_core *core = app->core;
    if (!core->vdet_seen) {
        return;
    }

    /* Format (12 octets) : V_DET_HI [mV], V_DET_HI - 1,25 V [mV signe], age [us]. */
    uint8_t payload[APP_DETECT_PAYLOAD_SIZE];
    const uint32_t now = app->now(app->user);

    wire_put32(payload + 0u, volts_to_u32_mv(core->vdet_hi_v));
    wire_put32(payload + 4u, volts_to_i32_mv_bits(core->vdet_half_v));
    wire_put32(payload + 8u, now - core->last_vdet_us);

    send_best_effort(app, MSG_DETECT, payload, sizeof(payload));
}

void app_conditions(fw_app *app)
{
    const fw_core *core = app->core;
    if (!core->cond_seen) {
        return;
    }

    /* Format (12 octets) : masque FW_COND_*, compteur de changements, age [us]. */
    uint8_t payload[APP_COND_PAYLOAD_SIZE];
    const uint32_t now = app->now(app->user);

    wire_put32(payload + 0u, core->cond_ok);
    wire_put32(payload + 4u, core->cond_changes);
    wire_put32(payload + 8u, now - core->last_cond_us);

    send_best_effort(app, MSG_CONDITIONS, payload, sizeof(payload));
}

void app_tr(fw_app *app, uint32_t index, uint32_t stamp_us, uint32_t interval_us,
            uint32_t rejected, uint32_t dropped)
{
    /* Format (20 octets) : index, horodatage, intervalle, rejetes, perdus. */
    uint8_t payload[APP_TR_PAYLOAD_SIZE];

    wire_put32(payload + 0u,  index);
    wire_put32(payload + 4u,  stamp_us);
    wire_put32(payload + 8u,  interval_us);
    wire_put32(payload + 12u, rejected);
    wire_put32(payload + 16u, dropped);

    send_best_effort(app, MSG_TR, payload, sizeof(payload));
}

/* ============================================================================
 * 5. Aiguillage des commandes recues du PC
 * ============================================================================ */

static void handle_pa_power(fw_app *app, const uint8_t *payload, uint16_t length)
{
    fw_core *core = app->core;

    if (length != APP_PA_POWER_PAYLOAD_SIZE || payload[0] > 1u) {
        reject_command(app, CMD_PA_POWER);
        return;
    }

    /* 0 = ouvrir le contacteur : coupe d'abord la RF si un tir est en cours. */
    if (payload[0] == 0u) {
        if (core->state == FW_FIRING || core->output.out) {
            fw_stop(core);
        }
        pa_set(app, false);
        send_reply(app, CMD_PA_POWER, true);
        return;
    }

    /* 1 = fermer le contacteur : refuse sans sortie PC10, en defaut ou en tir. */
    if (app->pa_power == NULL
        || core->faults != 0u
        || core->state == FW_FAULT
        || core->state == FW_FIRING
        || core->output.out) {
        send_reply(app, CMD_PA_POWER, false);
        return;
    }

    pa_set(app, true);
    send_reply(app, CMD_PA_POWER, true);
}

void app_command(void *user, uint8_t cmd, uint32_t seq, uint32_t sid,
                 const uint8_t *payload, uint16_t length)
{
    fw_app *app        = (fw_app *)user;
    fw_core *core      = app->core;
    const uint32_t now = app->now(app->user);

    /* Commandes d'arret prioritaires : toujours honorees (meme hors session active). */
    if (cmd == CMD_STOP) {
        fw_stop(core);
        send_reply(app, cmd, true);
        return;
    }
    if (cmd == CMD_ESTOP) {
        fw_fault(core, F_STOP);
        pa_set(app, false);
        send_reply(app, cmd, true);
        return;
    }

    /* Lecture de statut autorisee hors session (charge utile vide obligatoire). */
    if (cmd == CMD_STATUS) {
        if (length != 0u) {
            send_reply(app, cmd, false);
            return;
        }
        app_status(app);
        return;
    }

    /* Ouverture de session : autorisee uniquement au repos (non configure / hors tir). */
    if (cmd == CMD_SESSION) {
        if (length != 0u || sid == 0u || core->configured
            || core->state == FW_FIRING || core->output.out) {
            send_reply(app, cmd, false);
            return;
        }
        app->session         = sid;
        app->last_sequence   = seq;
        app->sequence_valid  = true;
        core->heartbeat_seen = false;
        send_reply(app, cmd, true);
        return;
    }

    /* Toutes les commandes suivantes exigent la session active et une sequence fraiche. */
    if (app->session == 0u
        || sid != app->session
        || !app->sequence_valid
        || !wire_new_sequence(app->last_sequence, seq)) {
        send_reply(app, cmd, false);
        return;
    }
    app->last_sequence = seq;

    switch (cmd) {
    case CMD_HEARTBEAT:
        if (length != 0u) {
            reject_command(app, cmd);
            break;
        }
        fw_heartbeat(core, now);
        send_reply(app, cmd, true);
        break;

    case CMD_CONFIG: {
        if (length != sizeof(fw_config)) {
            reject_command(app, cmd);
            break;
        }
        fw_config cfg;
        memcpy(&cfg, payload, sizeof(cfg));
        const uint32_t digest = wire_crc32(payload, length);
        send_reply(app, cmd, fw_configure(core, &cfg, digest, now));
        break;
    }

    case CMD_START:
        if (length != APP_START_PAYLOAD_SIZE) {
            reject_command(app, cmd);
            break;
        }
        /* Sequence Tomco : refuse sans defaut tant que PA_PWR_REQ < FW_PA_SETTLE_US. */
        if (app->pa_power != NULL && !pa_is_ready(app, now)) {
            send_reply(app, cmd, false);
            break;
        }
        app->duration(app->user, core->cfg.duration_us);
        send_reply(app, cmd, fw_start(core, wire_u32(payload), now));
        break;

    case CMD_CLEAR:
        if (length != 0u) {
            reject_command(app, cmd);
            break;
        }
        send_reply(app, cmd, app->clear_kill(app->user) && fw_clear(core, now));
        break;

    case CMD_PA_POWER:
        handle_pa_power(app, payload, length);
        break;

    default:
        reject_command(app, cmd);
        break;
    }
}
