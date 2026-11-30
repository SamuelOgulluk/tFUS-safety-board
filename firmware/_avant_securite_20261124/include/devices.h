#ifndef FW_DEVICES_H
#define FW_DEVICES_H
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>
typedef struct {
 bool (*prepare)(void *,unsigned mode,unsigned divider);
 bool (*transfer)(void *,const uint8_t *,uint8_t *,size_t);
 void (*select)(void *,unsigned device,bool active);
 void (*ldac)(void *,bool high);
 void (*delay_us)(void *,uint32_t);
 void *user;
} fw_bus;
bool dac80504_program(const fw_bus *,const uint16_t codes[4]);
bool mcp3208_read(const fw_bus *,unsigned channel,uint16_t *value);
#endif
