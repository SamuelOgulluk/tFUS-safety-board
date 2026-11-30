#ifndef FW_DEVICES_H
#define FW_DEVICES_H

#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>

/*
 * Acces au bus SPI partage entre le DAC80504 (seuils des comparateurs) et le
 * MCP3208 (surveillance). Le materiel est derriere ces fonctions, ce qui permet
 * de tester les pilotes sur PC avec un faux bus.
 */
typedef struct {
    bool (*prepare)(void *user, unsigned mode, unsigned divider);
    bool (*transfer)(void *user, const uint8_t *tx, uint8_t *rx, size_t length);
    void (*select)(void *user, unsigned device, bool active);
    void (*ldac)(void *user, bool high);
    void (*delay_us)(void *user, uint32_t microseconds);
    void *user;
} fw_bus;

/* ------------------------------------------------------------------------ */
/* DAC80504 : programmation des quatre seuils, en plusieurs petites etapes   */
/* ------------------------------------------------------------------------ */

/*
 * La programmation complete du DAC demande 21 trames SPI et dure plus de
 * 400 us. Une telle attente d'un seul tenant depasserait le delai accorde a la
 * boucle principale pour traiter un bloc de l'ADC rapide (500 us) et provoquerait
 * un faux defaut. La programmation est donc decoupee : chaque appel a
 * dac80504_job_step() fait UNE etape (au plus deux trames, environ 30 us).
 */
typedef enum {
    DAC_JOB_IDLE,       /* aucune programmation demandee            */
    DAC_JOB_BUSY,       /* en cours : rappeler dac80504_job_step()  */
    DAC_JOB_DONE,       /* terminee, seuils verrouilles et verifies */
    DAC_JOB_FAILED      /* un echange SPI ou une relecture a echoue */
} dac_job_state;

typedef struct {
    uint16_t codes[4];      /* codes 16 bits des quatre seuils          */
    uint8_t step;           /* prochaine etape a executer               */
    dac_job_state state;
} dac_job;

/* Prepare la programmation des quatre codes. N'accede pas au bus. */
void dac80504_job_start(dac_job *job, const uint16_t codes[4]);

/* Execute la prochaine etape. Retourne l'etat de la programmation. */
dac_job_state dac80504_job_step(const fw_bus *bus, dac_job *job);

/* Programmation d'un seul tenant (tests et banc) : enchaine toutes les etapes. */
bool dac80504_program(const fw_bus *bus, const uint16_t codes[4]);

/* ------------------------------------------------------------------------ */
/* MCP3208 : lecture d'une voie                                              */
/* ------------------------------------------------------------------------ */
bool mcp3208_read(const fw_bus *bus, unsigned channel, uint16_t *value);

#endif
