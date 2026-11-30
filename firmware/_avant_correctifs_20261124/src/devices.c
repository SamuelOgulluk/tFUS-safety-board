#include "devices.h"
static bool frame(const fw_bus *b,unsigned dev,const uint8_t tx[3],uint8_t rx[3]){
 b->select(b->user,dev,false);b->delay_us(b->user,2);b->select(b->user,dev,true);b->delay_us(b->user,1);
 bool ok=b->transfer(b->user,tx,rx,3);b->select(b->user,dev,false);b->delay_us(b->user,2);return ok;
}
static bool write_reg(const fw_bus *b,uint8_t reg,uint16_t val){uint8_t tx[3]={reg,(uint8_t)(val>>8),(uint8_t)val},rx[3];return frame(b,0,tx,rx);}
static bool read_reg(const fw_bus *b,uint8_t reg,uint16_t *val){uint8_t tx[3]={(uint8_t)(reg|0x80),0,0},rx[3];if(!frame(b,0,tx,rx))return false;tx[0]=0;if(!frame(b,0,tx,rx))return false;*val=(uint16_t)((uint16_t)rx[1]<<8)|rx[2];return true;}
bool dac80504_program(const fw_bus *b,const uint16_t codes[4]){
 /* All calls are from main, with CONFIG_VALID and Out LOW; CS readback itself disarms the hardware. */
 b->select(b->user,0,false);b->select(b->user,1,false);b->ldac(b->user,true);
 if(!b->prepare(b->user,1,8))return false;
 if(!write_reg(b,3,0x0000)||!write_reg(b,4,0x0000)||!write_reg(b,2,0xff0f))return false;
 uint16_t v;
 if(!read_reg(b,3,&v)||v!=0x0000||!read_reg(b,4,&v)||v!=0||!read_reg(b,2,&v)||v!=0xff0f)return false;
 for(unsigned j=0;j<4;j++)if(!write_reg(b,(uint8_t)(8+j),codes[j]))return false;
 for(unsigned j=0;j<4;j++)if(!read_reg(b,(uint8_t)(8+j),&v)||v!=codes[j])return false;
 b->ldac(b->user,false);b->delay_us(b->user,1);b->ldac(b->user,true);b->delay_us(b->user,2);return true;
}
bool mcp3208_read(const fw_bus *b,unsigned ch,uint16_t *value){
 if(ch>7||!value)return false;b->select(b->user,0,false);b->select(b->user,1,false);
 if(!b->prepare(b->user,0,64))return false;
 uint8_t tx[3]={(uint8_t)(6u|((ch>>2)&1u)),(uint8_t)((ch&3u)<<6),0},rx[3];
 /* Discard one complete conversion after the mux change, then reacquire. */
 if(!frame(b,1,tx,rx)||!frame(b,1,tx,rx))return false;
 *value=(uint16_t)(((uint16_t)(rx[1]&15u)<<8)|rx[2]);return true;
}
