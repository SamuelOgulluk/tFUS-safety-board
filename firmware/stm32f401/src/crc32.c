/*
 * Implementation compacte du CRC32 ISO-HDLC (table 16 entrees par quartet).
 *
 * La table occupe 64 octets en flash (contre 1 Ko pour une table de 256 entrees)
 * tout en etant environ 4 fois plus rapide qu'un calcul bit a bit.
 */

#include "crc32.h"

/* ============================================================================
 * 1. Constantes et table de quartets (polynome reflechi 0xEDB88320)
 * ============================================================================ */

#define CRC32_INIT_VALUE   0xFFFFFFFFu
#define CRC32_NIBBLE_MASK  0x0Fu
#define CRC32_NIBBLE_BITS  4u

static const uint32_t CRC32_NIBBLE_TABLE[16] = {
    0x00000000u, 0x1DB71064u, 0x3B6E20C8u, 0x26D930ACu,
    0x76DC4190u, 0x6B6B51F4u, 0x4DB26158u, 0x5005713Cu,
    0xEDB88320u, 0xF00F9344u, 0xD6D6A3E8u, 0xCB61B38Cu,
    0x9B64C2B0u, 0x86D3D2D4u, 0xA00AE278u, 0xBDBDF21Cu
};

/* ============================================================================
 * 2. Calcul du CRC32
 * ============================================================================ */

uint32_t fw_crc32(const uint8_t *data, size_t length)
{
    uint32_t crc = CRC32_INIT_VALUE;

    for (size_t i = 0u; i < length; i++) {
        /* Traite le quartet de poids faible puis le quartet de poids fort. */
        crc ^= data[i];
        crc = (crc >> CRC32_NIBBLE_BITS) ^ CRC32_NIBBLE_TABLE[crc & CRC32_NIBBLE_MASK];
        crc = (crc >> CRC32_NIBBLE_BITS) ^ CRC32_NIBBLE_TABLE[crc & CRC32_NIBBLE_MASK];
    }

    return ~crc;
}
