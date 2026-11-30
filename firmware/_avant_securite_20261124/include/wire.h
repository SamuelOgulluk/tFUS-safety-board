#ifndef FW_WIRE_H
#define FW_WIRE_H
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>
#define WIRE_MAX_PAYLOAD 128u
#define WIRE_MAX_FRAME (WIRE_MAX_PAYLOAD+18u)
enum { CMD_STATUS=1,CMD_SESSION=2,CMD_CONFIG=3,CMD_START=4,CMD_STOP=5,CMD_HEARTBEAT=6,CMD_CLEAR=7,CMD_ESTOP=8,CMD_PA_POWER=9,
       MSG_STATUS=0x80,MSG_ACK=0x81,MSG_ERROR=0x82,MSG_TR=0x83,MSG_RAILS=0x84,MSG_DETECT=0x85,MSG_CONDITIONS=0x86 };
typedef void (*wire_callback)(void *,uint8_t,uint32_t,uint32_t,const uint8_t *,uint16_t);
typedef struct {uint8_t data[WIRE_MAX_FRAME];uint16_t used,expected;uint32_t last_byte_us,errors;wire_callback callback;void *user;} wire_parser;
uint32_t wire_crc32(const uint8_t *,size_t);
void wire_init(wire_parser *,wire_callback,void *);
void wire_feed(wire_parser *,uint8_t,uint32_t now);
size_t wire_encode(uint8_t *,size_t,uint8_t,uint32_t,uint32_t,const uint8_t *,uint16_t);
uint32_t wire_u32(const uint8_t *);
void wire_put32(uint8_t *,uint32_t);
bool wire_new_sequence(uint32_t previous,uint32_t next);
#endif
