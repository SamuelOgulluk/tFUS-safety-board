#ifndef FW_APP_H
#define FW_APP_H
#include "safety_core.h"
#include "wire.h"
/* Delai minimal entre la fermeture du contacteur secteur de l'ampli (PA_PWR_REQ) et le deblocage de la gate (START) : appel de courant a la mise sous tension
   (25 A a 115 V, 40 A a 230 V d'apres Tomco) et sequence conseillee par Tomco : secteur, puis alimentation interne, puis deblocage. Sans sortie PA_PWR_REQ enregistree, aucune attente. */
#define FW_PA_SETTLE_US 2000000u
typedef struct {
 fw_core *core;
 uint32_t session,last_sequence,tx_sequence;
 bool sequence_valid;
 bool (*send)(void *,const uint8_t *,unsigned);
 uint32_t (*now)(void *);
 void (*duration)(void *,uint32_t);
 bool (*clear_kill)(void *);
 void (*pa_power)(void *,bool);
 bool pa_req;
 uint32_t pa_on_us; /* instant de la fermeture de PA_PWR_REQ (valide si pa_req) */
 void *user;
} fw_app;
void app_init(fw_app *,fw_core *,bool (*)(void *,const uint8_t *,unsigned),uint32_t (*)(void *),void (*)(void *,uint32_t),bool (*)(void *),void *);
void app_command(void *,uint8_t,uint32_t,uint32_t,const uint8_t *,uint16_t);
void app_status(fw_app *);
/* Alimentation de l'amplificateur (PA_PWR_REQ -> contacteur secteur externe). Sans rappel enregistre, la commande est refusee. */
void app_set_pa_power(fw_app *,void (*)(void *,bool));
void app_pa_poll(fw_app *);
/* Rails mesures par le MCU (type 0x84, 28 octets). Spontane, meilleur effort : une file pleine perd le message sans defaut. */
void app_rails(fw_app *);
/* Seuil de detection RF lu par le MCU (type 0x85, 12 octets). Spontane, meilleur effort, comme les rails. */
void app_detect(fw_app *);
/* Conditions de CLEAR_N (type 0x86, 12 octets) : masque, compteur de changements, age. Spontane, meilleur effort. */
void app_conditions(fw_app *);
void app_tr(fw_app *,uint32_t index,uint32_t stamp_us,uint32_t interval_us,uint32_t rejected,uint32_t dropped);
#endif
