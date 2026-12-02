/*
 * Pilotes des peripheriques SPI partages : DAC80504 (seuils) et MCP3208 (surveillance).
 *
 * L'acces materiel SPI est abstrait derriere `fw_bus`, ce qui permet de tester
 * les deux pilotes sur PC avec un bus simule et injection de pannes trame par trame.
 */

#ifndef FW_DEVICES_H
#define FW_DEVICES_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/* ============================================================================
 * 1. Abstraction du bus SPI partage
 * ============================================================================ */

typedef struct {
    bool (*prepare)(void *user, unsigned mode, unsigned divider);
    bool (*transfer)(void *user, const uint8_t *tx, uint8_t *rx, size_t length);
    void (*select)(void *user, unsigned device, bool active);
    void (*ldac)(void *user, bool high);
    void (*delay_us)(void *user, uint32_t microseconds);
    void *user;
} fw_bus;

/* ============================================================================
 * 2. DAC80504 : programmation asynchrone en petites etapes
 * ============================================================================ */

/*
 * La programmation complete du DAC80504 demande 21 trames SPI (> 400 us), ce qui
 * depasserait la latence maximale de traitement d'un bloc ADC rapide (500 us) si
 * elle etait bloquee d'un seul tenant. Elle est donc decoupee en etapes courtes
 * (~30 us par appel a `dac80504_job_step()`).
 */
typedef enum {
    DAC_JOB_IDLE,   /* Aucune programmation demandee             */
    DAC_JOB_BUSY,   /* En cours : rappeler dac80504_job_step()   */
    DAC_JOB_DONE,   /* Terminee, 4 seuils verrouilles et relus   */
    DAC_JOB_FAILED  /* Echec SPI ou ecart lors d'une relecture   */
} dac_job_state;

typedef struct {
    uint16_t codes[4];  /* Codes 16 bits des 4 seuils de comparateur */
    uint8_t step;       /* Prochaine etape a executer                */
    dac_job_state state;
} dac_job;

/* Prepare la programmation des 4 codes (n'accede pas encore au bus SPI). */
void dac80504_job_start(dac_job *job, const uint16_t codes[4]);

/* Execute une seule etape SPI et retourne l'etat courant du job. */
dac_job_state dac80504_job_step(const fw_bus *bus, dac_job *job);

/* Programmation bloquante d'un seul tenant (utilisee sur banc et en tests). */
bool dac80504_program(const fw_bus *bus, const uint16_t codes[4]);

/* ============================================================================
 * 3. MCP3208 : lecture d'une voie analogique (12 bits)
 * ============================================================================ */

bool mcp3208_read(const fw_bus *bus, unsigned channel, uint16_t *value);

#endif /* FW_DEVICES_H */
