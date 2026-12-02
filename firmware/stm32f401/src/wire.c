/*
 * Encodage et decodage des trames binaires PC <-> carte (`wire.h`).
 */

#include "wire.h"

#include "crc32.h"
#include "fw_memory.h"

/* ============================================================================
 * 1. Constantes de structure de trame
 * ============================================================================ */

#define WIRE_SYNC_BYTE_0          0xA5u
#define WIRE_SYNC_BYTE_1          0x5Au
#define WIRE_PROTOCOL_VERSION     1u

/* Offsets des champs dans une trame brute */
#define WIRE_OFF_SYNC0            0u
#define WIRE_OFF_SYNC1            1u
#define WIRE_OFF_VERSION          2u
#define WIRE_OFF_TYPE             3u
#define WIRE_OFF_LEN_LO           4u
#define WIRE_OFF_LEN_HI           5u
#define WIRE_OFF_SEQ              6u
#define WIRE_OFF_SESSION          10u
#define WIRE_OFF_PAYLOAD          14u

/* Nombre d'octets recus avant de connaitre version + longueur (sync..len_hi). */
#define WIRE_PREFIX_LEN_END       6u

/* Nombre d'octets d'en-tete couverts par le CRC32 (version..session = 12 octets). */
#define WIRE_CRC_HEADER_BYTES     (WIRE_OFF_PAYLOAD - WIRE_OFF_VERSION)

/* Delai maximal entre deux octets consecutifs d'une meme trame (50 ms). */
#define WIRE_INTERBYTE_TIMEOUT_US 50000u

/* Demi-espace de sequence 32 bits pour la comparaison anti-rejeu (RFC 1982). */
#define WIRE_SEQ_HALF_RANGE       0x80000000u

/* ============================================================================
 * 2. Utilitaires little-endian, CRC et numero de sequence
 * ============================================================================ */

uint32_t wire_u32(const uint8_t *src)
{
    return ((uint32_t)src[0])
         | ((uint32_t)src[1] << 8)
         | ((uint32_t)src[2] << 16)
         | ((uint32_t)src[3] << 24);
}

void wire_put32(uint8_t *dst, uint32_t value)
{
    for (unsigned i = 0u; i < 4u; i++) {
        dst[i] = (uint8_t)(value >> (8u * i));
    }
}

uint32_t wire_crc32(const uint8_t *data, size_t length)
{
    return fw_crc32(data, length);
}

bool wire_new_sequence(uint32_t previous, uint32_t next)
{
    const uint32_t delta = next - previous;
    return (delta != 0u) && (delta < WIRE_SEQ_HALF_RANGE);
}

/* ============================================================================
 * 3. Encodage et decodage de trames
 * ============================================================================ */

void wire_init(wire_parser *parser, wire_callback callback, void *user)
{
    memset(parser, 0, sizeof(*parser));
    parser->callback = callback;
    parser->user     = user;
}

size_t wire_encode(uint8_t *dst, size_t capacity, uint8_t type,
                   uint32_t sequence, uint32_t session,
                   const uint8_t *payload, uint16_t length)
{
    const size_t total_len = (size_t)length + WIRE_OVERHEAD;
    if (length > WIRE_MAX_PAYLOAD || capacity < total_len) {
        return 0u;
    }

    dst[WIRE_OFF_SYNC0]   = WIRE_SYNC_BYTE_0;
    dst[WIRE_OFF_SYNC1]   = WIRE_SYNC_BYTE_1;
    dst[WIRE_OFF_VERSION] = WIRE_PROTOCOL_VERSION;
    dst[WIRE_OFF_TYPE]    = type;
    dst[WIRE_OFF_LEN_LO]  = (uint8_t)(length & 0xFFu);
    dst[WIRE_OFF_LEN_HI]  = (uint8_t)(length >> 8);
    wire_put32(dst + WIRE_OFF_SEQ, sequence);
    wire_put32(dst + WIRE_OFF_SESSION, session);

    if (length > 0u) {
        memcpy(dst + WIRE_OFF_PAYLOAD, payload, length);
    }

    const uint32_t crc = wire_crc32(dst + WIRE_OFF_VERSION,
                                    (size_t)length + WIRE_CRC_HEADER_BYTES);
    wire_put32(dst + WIRE_OFF_PAYLOAD + length, crc);
    return total_len;
}

void wire_feed(wire_parser *parser, uint8_t byte, uint32_t now_us)
{
    /* Abandonne une trame incomplete restee muette plus de 50 ms. */
    if (parser->used > 0u && (now_us - parser->last_byte_us) > WIRE_INTERBYTE_TIMEOUT_US) {
        parser->used     = 0u;
        parser->expected = 0u;
        parser->errors++;
    }
    parser->last_byte_us = now_us;

    /* Recherche des deux octets de synchronisation 0xA5, 0x5A. */
    if (parser->used == 0u) {
        if (byte == WIRE_SYNC_BYTE_0) {
            parser->data[parser->used++] = byte;
        }
        return;
    }
    if (parser->used == 1u) {
        if (byte == WIRE_SYNC_BYTE_1) {
            parser->data[parser->used++] = byte;
        } else if (byte != WIRE_SYNC_BYTE_0) {
            parser->used = 0u;
        }
        return;
    }

    /* Garde anti-debordement du tampon. */
    if (parser->used >= WIRE_MAX_FRAME) {
        parser->used = 0u;
        parser->errors++;
        return;
    }

    parser->data[parser->used++] = byte;

    /* A l'octet 6, la version et la longueur sont connues : calcul de la taille finale. */
    if (parser->used == WIRE_PREFIX_LEN_END) {
        const uint16_t payload_len = (uint16_t)(parser->data[WIRE_OFF_LEN_LO]
                                   | ((uint16_t)parser->data[WIRE_OFF_LEN_HI] << 8));
        if (payload_len > WIRE_MAX_PAYLOAD
            || parser->data[WIRE_OFF_VERSION] != WIRE_PROTOCOL_VERSION) {
            parser->used = 0u;
            parser->errors++;
            return;
        }
        parser->expected = (uint16_t)(WIRE_OVERHEAD + payload_len);
    }

    /* Trame complete recue : verification du CRC32 et declenchement du rappel. */
    if (parser->expected > 0u && parser->used == parser->expected) {
        const uint16_t payload_len = (uint16_t)(parser->expected - WIRE_OVERHEAD);
        const uint32_t computed    = wire_crc32(parser->data + WIRE_OFF_VERSION,
                                                (size_t)payload_len + WIRE_CRC_HEADER_BYTES);
        const uint32_t received    = wire_u32(parser->data + WIRE_OFF_PAYLOAD + payload_len);

        parser->used     = 0u;
        parser->expected = 0u;

        if (computed == received) {
            parser->callback(parser->user,
                             parser->data[WIRE_OFF_TYPE],
                             wire_u32(parser->data + WIRE_OFF_SEQ),
                             wire_u32(parser->data + WIRE_OFF_SESSION),
                             parser->data + WIRE_OFF_PAYLOAD,
                             payload_len);
        } else {
            parser->errors++;
        }
    }
}
