/*
 * Prototypes memoire pour environnement freestanding (sans libc).
 *
 * Implementations fournies dans `src/runtime.c`, avec les alias EABI ARM
 * (`__aeabi_memcpy*`, `__aeabi_memclr*`, `__aeabi_memset`).
 */

#ifndef FW_MEMORY_H
#define FW_MEMORY_H

#include <stddef.h>

void *memcpy(void *dst, const void *src, size_t count);
void *memset(void *dst, int value, size_t count);

#endif /* FW_MEMORY_H */
