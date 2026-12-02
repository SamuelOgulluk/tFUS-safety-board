/*
 * Couche applicative du protocole PC <-> carte de securite.
 *
 * Gere la session PC, la validation anti-rejeu des numeros de sequence,
 * l'aiguillage des commandes (`CMD_*`), la temporisation du contacteur secteur
 * de l'amplificateur (`PA_PWR_REQ`) et l'encodage des messages de telemetrie
 * (`MSG_STATUS`, `MSG_RAILS`, `MSG_DETECT`, `MSG_CONDITIONS`, `MSG_TR`).
 */

#ifndef FW_APP_H
#define FW_APP_H

#include "safety_core.h"
#include "wire.h"

/* ============================================================================
 * 1. Constantes de sequence secteur amplificateur (Tomco)
 * ============================================================================ */

/*
 * Delai minimal (2 s) entre la fermeture du contacteur secteur de l'ampli
 * (`PA_PWR_REQ`) et le deblocage de la gate (`CMD_START`).
 * Suit la sequence recommandee par Tomco (appel de courant 25 A a 115 V / 40 A
 * a 230 V, puis stabilisation de l'alimentation interne avant gate).
 * Sans rappel `pa_power` enregistre, aucune attente n'est appliquee.
 */
#define FW_PA_SETTLE_US 2000000u

/* ============================================================================
 * 2. Etat de la couche applicative
 * ============================================================================ */

typedef struct {
    fw_core *core;
    uint32_t session;         /* Identifiant de la session PC active (0 = aucune) */
    uint32_t last_sequence;   /* Dernier numero de sequence accepte               */
    uint32_t tx_sequence;     /* Compteur de sequence des trames emises           */
    bool sequence_valid;

    /* Rappels materiels / systeme */
    bool (*send)(void *user, const uint8_t *data, unsigned length);
    uint32_t (*now)(void *user);
    void (*duration)(void *user, uint32_t duration_us);
    bool (*clear_kill)(void *user);
    void (*pa_power)(void *user, bool on);

    /* Etat du contacteur secteur de l'amplificateur */
    bool pa_req;              /* Vrai si PA_PWR_REQ est commande ferme            */
    uint32_t pa_on_us;        /* Instant de fermeture de PA_PWR_REQ               */
    void *user;
} fw_app;

/* ============================================================================
 * 3. Interface publique
 * ============================================================================ */

void app_init(fw_app *app, fw_core *core,
              bool (*send)(void *user, const uint8_t *data, unsigned length),
              uint32_t (*now)(void *user),
              void (*duration)(void *user, uint32_t duration_us),
              bool (*clear_kill)(void *user),
              void *user);

/* Traite une trame valide recue depuis `wire_feed()`. */
void app_command(void *user, uint8_t cmd, uint32_t seq, uint32_t sid,
                 const uint8_t *payload, uint16_t length);

/* Enregistre le rappel pilotant `PA_PWR_REQ` (PC10 -> contacteur secteur). */
void app_set_pa_power(fw_app *app, void (*pa_power)(void *user, bool on));

/* Ouvre immediatement le contacteur PA en cas de defaut grave (ESTOP/HOST/RF_STUCK). */
void app_pa_poll(fw_app *app);

/* Telemetrie : statut complet (type 0x80, 96 octets). */
void app_status(fw_app *app);

/* Telemetrie meilleur effort : rails MCU (type 0x84, 28 octets). */
void app_rails(fw_app *app);

/* Telemetrie meilleur effort : seuil de detection RF (type 0x85, 12 octets). */
void app_detect(fw_app *app);

/* Telemetrie meilleur effort : conditions de CLEAR_N (type 0x86, 12 octets). */
void app_conditions(fw_app *app);

/* Telemetrie meilleur effort : evenement declencheur IRM TR (type 0x83, 20 octets). */
void app_tr(fw_app *app, uint32_t index, uint32_t stamp_us, uint32_t interval_us,
            uint32_t rejected, uint32_t dropped);

#endif /* FW_APP_H */
