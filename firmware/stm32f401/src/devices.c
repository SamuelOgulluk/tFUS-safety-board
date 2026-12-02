#include "devices.h"

/* Numeros de peripheriques pour fw_bus.select() */
enum {
    DEVICE_DAC = 0,
    DEVICE_ADC = 1
};

/* Registres du DAC80504 utilises ici */
enum {
    DAC_REG_SYNC   = 2,         /* SYNC : mise a jour synchrone des sorties (LDAC)    */
    DAC_REG_CONFIG = 3,         /* CONFIG : reference interne, alarmes, CRC           */
    DAC_REG_GAIN   = 4,         /* GAIN : gain de sortie et diviseur de reference     */
    DAC_REG_DATA0  = 8          /* registres de donnees des voies 0 a 3 (8, 9, 10, 11) */
};

#define DAC_READ_FLAG        0x80u     /* bit 7 de l'octet de commande : lecture        */
#define DAC_SYNC_VALUE       0xFF0Fu   /* SYNC : bits reserves conserves (reset FF00), synchro des 4 voies sur LDAC */
#define DAC_SPI_MODE         1u        /* mode SPI du DAC (CPHA=1)                      */
#define DAC_SPI_DIVIDER      8u        /* horloge SPI = horloge bus / 8                 */
#define ADC_SPI_MODE         0u
#define ADC_SPI_DIVIDER      64u       /* MCP3208 : horloge lente, 625 kHz              */

/* ------------------------------------------------------------------------ */
/* Echange d'une trame de 3 octets avec un peripherique                      */
/* ------------------------------------------------------------------------ */

/* Chip select bas pendant la trame, avec les temps de garde du peripherique. */
static bool frame(const fw_bus *bus, unsigned device, const uint8_t tx[3], uint8_t rx[3])
{
    bus->select(bus->user, device, false);
    bus->delay_us(bus->user, 2);
    bus->select(bus->user, device, true);
    bus->delay_us(bus->user, 1);

    bool ok = bus->transfer(bus->user, tx, rx, 3);

    bus->select(bus->user, device, false);
    bus->delay_us(bus->user, 2);
    return ok;
}

/* ------------------------------------------------------------------------ */
/* DAC80504 : lecture et ecriture d'un registre                              */
/* ------------------------------------------------------------------------ */

static bool dac_write_register(const fw_bus *bus, uint8_t reg, uint16_t value)
{
    const uint8_t tx[3] = { reg, (uint8_t)(value >> 8), (uint8_t)value };
    uint8_t rx[3];

    return frame(bus, DEVICE_DAC, tx, rx);
}

/* Une lecture demande deux trames : la demande, puis la reponse. */
static bool dac_read_register(const fw_bus *bus, uint8_t reg, uint16_t *value)
{
    uint8_t tx[3] = { (uint8_t)(reg | DAC_READ_FLAG), 0, 0 };
    uint8_t rx[3];

    if (!frame(bus, DEVICE_DAC, tx, rx)) {
        return false;
    }

    tx[0] = 0;
    if (!frame(bus, DEVICE_DAC, tx, rx)) {
        return false;
    }

    *value = (uint16_t)(((uint16_t)rx[1] << 8) | rx[2]);
    return true;
}

/* Relit un registre et verifie qu'il contient bien la valeur attendue. */
static bool dac_verify_register(const fw_bus *bus, uint8_t reg, uint16_t expected)
{
    uint16_t value;

    return dac_read_register(bus, reg, &value) && value == expected;
}

/* ------------------------------------------------------------------------ */
/* DAC80504 : programmation en etapes                                        */
/* ------------------------------------------------------------------------ */

/*
 * Liste des etapes. L'ordre est celui de la programmation d'un seul tenant :
 *   1. configuration (trois ecritures puis trois relectures),
 *   2. ecriture des quatre codes, puis relecture des quatre codes,
 *   3. impulsion LDAC qui transfere les codes vers les sorties.
 * Le nombre total de trames SPI reste 21, comme avant le decoupage.
 */
enum {
    STEP_WRITE_SYNC,
    STEP_WRITE_BROADCAST,
    STEP_WRITE_CONFIG,
    STEP_VERIFY_SYNC,
    STEP_VERIFY_BROADCAST,
    STEP_VERIFY_CONFIG,
    STEP_WRITE_DATA0,       /* quatre etapes consecutives : voies 0 a 3 */
    STEP_VERIFY_DATA0 = STEP_WRITE_DATA0 + 4,
    STEP_LATCH_OUTPUTS = STEP_VERIFY_DATA0 + 4,
    STEP_COUNT
};

/*
 * Remet le bus dans la configuration du DAC. A faire a CHAQUE etape : entre deux
 * etapes, la boucle principale peut avoir lu le MCP3208, qui utilise un autre
 * mode SPI et une autre vitesse.
 */
static bool dac_prepare_bus(const fw_bus *bus)
{
    bus->select(bus->user, DEVICE_DAC, false);
    bus->select(bus->user, DEVICE_ADC, false);
    bus->ldac(bus->user, true);

    return bus->prepare(bus->user, DAC_SPI_MODE, DAC_SPI_DIVIDER);
}

/* Execute l'etape numero `step`. Retourne false si elle a echoue. */
static bool dac_run_step(const fw_bus *bus, const dac_job *job, unsigned step)
{
    if (step == STEP_WRITE_SYNC) {
        return dac_write_register(bus, DAC_REG_CONFIG, 0x0000);
    }
    if (step == STEP_WRITE_BROADCAST) {
        return dac_write_register(bus, DAC_REG_GAIN, 0x010F);
    }
    if (step == STEP_WRITE_CONFIG) {
        return dac_write_register(bus, DAC_REG_SYNC, DAC_SYNC_VALUE);
    }
    if (step == STEP_VERIFY_SYNC) {
        return dac_verify_register(bus, DAC_REG_CONFIG, 0x0000);
    }
    if (step == STEP_VERIFY_BROADCAST) {
        return dac_verify_register(bus, DAC_REG_GAIN, 0x010F);
    }
    if (step == STEP_VERIFY_CONFIG) {
        return dac_verify_register(bus, DAC_REG_SYNC, DAC_SYNC_VALUE);
    }

    if (step >= STEP_WRITE_DATA0 && step < STEP_WRITE_DATA0 + 4) {
        unsigned channel = step - STEP_WRITE_DATA0;
        return dac_write_register(bus, (uint8_t)(DAC_REG_DATA0 + channel), job->codes[channel]);
    }
    if (step >= STEP_VERIFY_DATA0 && step < STEP_VERIFY_DATA0 + 4) {
        unsigned channel = step - STEP_VERIFY_DATA0;
        return dac_verify_register(bus, (uint8_t)(DAC_REG_DATA0 + channel), job->codes[channel]);
    }

    if (step == STEP_LATCH_OUTPUTS) {
        /* Impulsion basse sur LDAC : les codes passent sur les sorties. */
        bus->ldac(bus->user, false);
        bus->delay_us(bus->user, 1);
        bus->ldac(bus->user, true);
        bus->delay_us(bus->user, 2);
        return true;
    }

    return false;   /* numero d'etape inconnu : echec par prudence */
}

void dac80504_job_start(dac_job *job, const uint16_t codes[4])
{
    for (unsigned channel = 0; channel < 4; channel++) {
        job->codes[channel] = codes[channel];
    }
    job->step = 0;
    job->state = DAC_JOB_BUSY;
}

dac_job_state dac80504_job_step(const fw_bus *bus, dac_job *job)
{
    /* Appel hors programmation : on ne touche pas au bus. */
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
        /* une etape par tour ; l'arret est garanti par STEP_COUNT */
    }

    return job.state == DAC_JOB_DONE;
}

/* ------------------------------------------------------------------------ */
/* MCP3208                                                                   */
/* ------------------------------------------------------------------------ */

bool mcp3208_read(const fw_bus *bus, unsigned channel, uint16_t *value)
{
    if (channel > 7 || value == NULL) {
        return false;
    }

    bus->select(bus->user, DEVICE_DAC, false);
    bus->select(bus->user, DEVICE_ADC, false);
    if (!bus->prepare(bus->user, ADC_SPI_MODE, ADC_SPI_DIVIDER)) {
        return false;
    }

    /* Bit de depart, mode simple, bit D2 ; puis D1 et D0 ; puis un octet de lecture. */
    uint8_t tx[3] = {
        (uint8_t)(6u | ((channel >> 2) & 1u)),
        (uint8_t)((channel & 3u) << 6),
        0
    };
    uint8_t rx[3];

    /*
     * La premiere conversion apres un changement de voie est jetee (le
     * multiplexeur doit se stabiliser) ; on garde la seconde.
     */
    if (!frame(bus, DEVICE_ADC, tx, rx) || !frame(bus, DEVICE_ADC, tx, rx)) {
        return false;
    }

    *value = (uint16_t)(((uint16_t)(rx[1] & 15u) << 8) | rx[2]);
    return true;
}
