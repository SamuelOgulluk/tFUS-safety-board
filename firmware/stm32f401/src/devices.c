/*
 * Pilotes DAC80504 (4 seuils 16 bits) et MCP3208 (ADC 8 voies 12 bits) sur SPI.
 */

#include "devices.h"

/* ============================================================================
 * 1. Constantes SPI, registres DAC80504 et protocole MCP3208
 * ============================================================================ */

/* Numeros de peripheriques passes a `fw_bus.select()` */
enum {
    DEVICE_DAC = 0u,
    DEVICE_ADC = 1u
};

/* Adresses des registres DAC80504 utilises */
enum {
    DAC_REG_SYNC   = 2u, /* SYNC   : mise a jour synchrone des 4 voies sur LDAC */
    DAC_REG_CONFIG = 3u, /* CONFIG : reference interne active, pas de powerdown */
    DAC_REG_GAIN   = 4u, /* GAIN   : diviseur ref = 2, gain sortie = 2 (0 a VREF) */
    DAC_REG_DATA0  = 8u  /* DATA0..3 : registres de donnees voies 0..3 (8..11)  */
};

/* Constantes SPI communes (trames de 24 bits = 3 octets) */
#define SPI_FRAME_BYTES             3u
#define SPI_CS_PRE_DELAY_US         2u  /* Garde avant descente CS              */
#define SPI_CS_SETUP_DELAY_US       1u  /* Temps d'etablissement apres CS bas   */
#define SPI_CS_POST_DELAY_US        2u  /* Temps de maintien apres remontee CS  */

/* Configuration du DAC80504 */
#define DAC_CHANNEL_COUNT           4u
#define DAC_READ_FLAG               0x80u   /* Bit 7 de l'octet de commande = lecture */
#define DAC_NOOP_CMD                0x00u   /* Trame nulle pour recuperer la reponse  */
#define DAC_CONFIG_VALUE            0x0000u /* Reference interne ON, canaux actifs    */
#define DAC_GAIN_VALUE              0x010Fu /* REFDIV-EN (bit 8) + BUFF0..3-GAIN (bits 3:0) : ref /2, gain x2, comme les broches REFDIV et GAIN a 3,3 V */
#define DAC_SYNC_VALUE              0xFF0Fu /* Bits reserves 0xFF00 + synchro LDAC 4 voies */
#define DAC_SPI_MODE                1u      /* Mode SPI 1 (CPOL=0, CPHA=1)            */
#define DAC_SPI_DIVIDER             8u      /* Horloge SPI = PCLK1 / 8 = 5 MHz        */
#define DAC_LDAC_PULSE_US           1u      /* Impulsion basse sur LDAC               */
#define DAC_LDAC_POST_DELAY_US      2u

/* Configuration et encodage de commande du MCP3208 */
#define MCP3208_MAX_CHANNEL         7u
#define MCP3208_SPI_MODE            0u      /* Mode SPI 0 (CPOL=0, CPHA=0)            */
#define MCP3208_SPI_DIVIDER         64u     /* Horloge lente = PCLK1 / 64 = 625 kHz   */
#define MCP3208_START_SINGLE_ENDED  0x06u   /* 0b110 : bit Start (1) + Single-Ended (1) */
#define MCP3208_RESULT_HI_MASK      0x0Fu   /* 4 bits de poids fort du resultat 12 bits */

/* ============================================================================
 * 2. Echange d'une trame SPI de 3 octets
 * ============================================================================ */

static bool spi_exchange_frame(const fw_bus *bus, unsigned device,
                               const uint8_t tx[SPI_FRAME_BYTES],
                               uint8_t rx[SPI_FRAME_BYTES])
{
    bus->select(bus->user, device, false);
    bus->delay_us(bus->user, SPI_CS_PRE_DELAY_US);
    bus->select(bus->user, device, true);
    bus->delay_us(bus->user, SPI_CS_SETUP_DELAY_US);

    const bool ok = bus->transfer(bus->user, tx, rx, SPI_FRAME_BYTES);

    bus->select(bus->user, device, false);
    bus->delay_us(bus->user, SPI_CS_POST_DELAY_US);
    return ok;
}

/* ============================================================================
 * 3. Acces registres du DAC80504
 * ============================================================================ */

static bool dac_write_register(const fw_bus *bus, uint8_t reg, uint16_t value)
{
    const uint8_t tx[SPI_FRAME_BYTES] = {
        reg,
        (uint8_t)(value >> 8),
        (uint8_t)(value & 0xFFu)
    };
    uint8_t rx[SPI_FRAME_BYTES];

    return spi_exchange_frame(bus, DEVICE_DAC, tx, rx);
}

/* Une lecture DAC80504 demande deux trames : requete (bit 7 = 1), puis trame nulle. */
static bool dac_read_register(const fw_bus *bus, uint8_t reg, uint16_t *value)
{
    uint8_t tx[SPI_FRAME_BYTES] = { (uint8_t)(reg | DAC_READ_FLAG), 0u, 0u };
    uint8_t rx[SPI_FRAME_BYTES];

    if (!spi_exchange_frame(bus, DEVICE_DAC, tx, rx)) {
        return false;
    }

    tx[0] = DAC_NOOP_CMD;
    if (!spi_exchange_frame(bus, DEVICE_DAC, tx, rx)) {
        return false;
    }

    *value = (uint16_t)(((uint16_t)rx[1] << 8) | rx[2]);
    return true;
}

static bool dac_verify_register(const fw_bus *bus, uint8_t reg, uint16_t expected)
{
    uint16_t readback = 0u;
    return dac_read_register(bus, reg, &readback) && (readback == expected);
}

/* ============================================================================
 * 4. Machine a etats de programmation du DAC80504 (21 trames SPI au total)
 * ============================================================================ */

/*
 * Ordre exact des etapes :
 *   1. Ecriture CONFIG, GAIN, SYNC (3 trames)
 *   2. Relecture/verification CONFIG, GAIN, SYNC (6 trames)
 *   3. Ecriture DATA0..DATA3 (4 trames)
 *   4. Relecture/verification DATA0..DATA3 (8 trames)
 *   5. Impulsion LDAC pour basculer simultanement les 4 sorties (0 trame)
 * Total : 3 + 6 + 4 + 8 = 21 trames SPI.
 */
enum {
    STEP_WRITE_CONFIG = 0u,
    STEP_WRITE_GAIN,
    STEP_WRITE_SYNC,
    STEP_VERIFY_CONFIG,
    STEP_VERIFY_GAIN,
    STEP_VERIFY_SYNC,
    STEP_WRITE_DATA0,
    STEP_VERIFY_DATA0  = STEP_WRITE_DATA0 + DAC_CHANNEL_COUNT,
    STEP_LATCH_OUTPUTS = STEP_VERIFY_DATA0 + DAC_CHANNEL_COUNT,
    STEP_COUNT
};

/*
 * Reconfigure le bus SPI pour le DAC a CHAQUE etape : le MCP3208 (mode 0,
 * diviseur 64) peut avoir ete lu entre deux etapes par la boucle principale.
 */
static bool dac_prepare_bus(const fw_bus *bus)
{
    bus->select(bus->user, DEVICE_DAC, false);
    bus->select(bus->user, DEVICE_ADC, false);
    bus->ldac(bus->user, true);

    return bus->prepare(bus->user, DAC_SPI_MODE, DAC_SPI_DIVIDER);
}

static bool dac_run_step(const fw_bus *bus, const dac_job *job, unsigned step)
{
    if (step == STEP_WRITE_CONFIG) {
        return dac_write_register(bus, DAC_REG_CONFIG, DAC_CONFIG_VALUE);
    }
    if (step == STEP_WRITE_GAIN) {
        return dac_write_register(bus, DAC_REG_GAIN, DAC_GAIN_VALUE);
    }
    if (step == STEP_WRITE_SYNC) {
        return dac_write_register(bus, DAC_REG_SYNC, DAC_SYNC_VALUE);
    }
    if (step == STEP_VERIFY_CONFIG) {
        return dac_verify_register(bus, DAC_REG_CONFIG, DAC_CONFIG_VALUE);
    }
    if (step == STEP_VERIFY_GAIN) {
        return dac_verify_register(bus, DAC_REG_GAIN, DAC_GAIN_VALUE);
    }
    if (step == STEP_VERIFY_SYNC) {
        return dac_verify_register(bus, DAC_REG_SYNC, DAC_SYNC_VALUE);
    }

    if (step >= STEP_WRITE_DATA0 && step < (STEP_WRITE_DATA0 + DAC_CHANNEL_COUNT)) {
        const unsigned ch = step - STEP_WRITE_DATA0;
        return dac_write_register(bus, (uint8_t)(DAC_REG_DATA0 + ch), job->codes[ch]);
    }
    if (step >= STEP_VERIFY_DATA0 && step < (STEP_VERIFY_DATA0 + DAC_CHANNEL_COUNT)) {
        const unsigned ch = step - STEP_VERIFY_DATA0;
        return dac_verify_register(bus, (uint8_t)(DAC_REG_DATA0 + ch), job->codes[ch]);
    }

    if (step == STEP_LATCH_OUTPUTS) {
        bus->ldac(bus->user, false);
        bus->delay_us(bus->user, DAC_LDAC_PULSE_US);
        bus->ldac(bus->user, true);
        bus->delay_us(bus->user, DAC_LDAC_POST_DELAY_US);
        return true;
    }

    return false;
}

void dac80504_job_start(dac_job *job, const uint16_t codes[4])
{
    for (unsigned ch = 0u; ch < DAC_CHANNEL_COUNT; ch++) {
        job->codes[ch] = codes[ch];
    }
    job->step  = 0u;
    job->state = DAC_JOB_BUSY;
}

dac_job_state dac80504_job_step(const fw_bus *bus, dac_job *job)
{
    if (job->state != DAC_JOB_BUSY) {
        return job->state;
    }

    if (!dac_prepare_bus(bus) || !dac_run_step(bus, job, job->step)) {
        job->state = DAC_JOB_FAILED;
        return job->state;
    }

    job->step++;
    if (job->step >= STEP_COUNT) {
        job->state = DAC_JOB_DONE;
    }
    return job->state;
}

bool dac80504_program(const fw_bus *bus, const uint16_t codes[4])
{
    dac_job job;

    dac80504_job_start(&job, codes);
    while (dac80504_job_step(bus, &job) == DAC_JOB_BUSY) {
        /* Termine au bout de STEP_COUNT appels. */
    }
    return job.state == DAC_JOB_DONE;
}

/* ============================================================================
 * 5. Lecture d'une voie du MCP3208 (ADC externe 12 bits)
 * ============================================================================ */

bool mcp3208_read(const fw_bus *bus, unsigned channel, uint16_t *value)
{
    if (channel > MCP3208_MAX_CHANNEL || value == NULL) {
        return false;
    }

    bus->select(bus->user, DEVICE_DAC, false);
    bus->select(bus->user, DEVICE_ADC, false);
    if (!bus->prepare(bus->user, MCP3208_SPI_MODE, MCP3208_SPI_DIVIDER)) {
        return false;
    }

    /* Octet 0 : [0 0 0 0 0 Start SGL D2], Octet 1 : [D1 D0 0 0 0 0 0 0], Octet 2 : 0. */
    const uint8_t tx[SPI_FRAME_BYTES] = {
        (uint8_t)(MCP3208_START_SINGLE_ENDED | ((channel >> 2) & 1u)),
        (uint8_t)((channel & 3u) << 6),
        0u
    };
    uint8_t rx[SPI_FRAME_BYTES];

    /* Premiere conversion jetee pour laisser le multiplexeur se stabiliser. */
    if (!spi_exchange_frame(bus, DEVICE_ADC, tx, rx)
        || !spi_exchange_frame(bus, DEVICE_ADC, tx, rx)) {
        return false;
    }

    *value = (uint16_t)(((uint16_t)(rx[1] & MCP3208_RESULT_HI_MASK) << 8) | rx[2]);
    return true;
}
