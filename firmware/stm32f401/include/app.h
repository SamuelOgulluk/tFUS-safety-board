#ifndef FW_APP_H
#define FW_APP_H
#include "safety_core.h"
#include "wire.h"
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
void app_tr(fw_app *,uint32_t index,uint32_t stamp_us,uint32_t interval_us,uint32_t rejected,uint32_t dropped);
#endif
