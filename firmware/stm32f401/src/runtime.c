/*
 * Primitives memoire freestanding (sans libc) et points d'entree ARM EABI.
 *
 * Le compilateur (clang/zig) emet des appels aux symboles `__aeabi_memcpy*`,
 * `__aeabi_memclr*` et `__aeabi_memset` pour les copies/initialisations de
 * structures en mode freestanding.
 */

#include "fw_memory.h"

/* ============================================================================
 * 1. Primitives C standard
 * ============================================================================ */

void *memcpy(void *dst, const void *src, size_t count)
{
    unsigned char *out       = (unsigned char *)dst;
    const unsigned char *in  = (const unsigned char *)src;

    for (size_t i = 0u; i < count; i++) {
        out[i] = in[i];
    }
    return dst;
}

void *memset(void *dst, int value, size_t count)
{
    unsigned char *out = (unsigned char *)dst;

    for (size_t i = 0u; i < count; i++) {
        out[i] = (unsigned char)value;
    }
    return dst;
}

/* ============================================================================
 * 2. Alias ARM EABI (ABI Cortex-M4)
 * ============================================================================ */

void __aeabi_memcpy(void *dst, const void *src, size_t count)
{
    memcpy(dst, src, count);
}

void __aeabi_memcpy4(void *dst, const void *src, size_t count)
{
    memcpy(dst, src, count);
}

void __aeabi_memcpy8(void *dst, const void *src, size_t count)
{
    memcpy(dst, src, count);
}

void __aeabi_memclr(void *dst, size_t count)
{
    memset(dst, 0, count);
}

void __aeabi_memclr4(void *dst, size_t count)
{
    memset(dst, 0, count);
}

void __aeabi_memclr8(void *dst, size_t count)
{
    memset(dst, 0, count);
}

void __aeabi_memset(void *dst, size_t count, int value)
{
    memset(dst, value, count);
}
