// SPDX-License-Identifier: GPL-2.0-only
// Four four-byte updates per iteration, using two unaligned eight-byte reads.
#include "api.h"
using u64=unsigned long long;
struct Tables {u32 value[4][256];};
constexpr Tables makeTables(){
 Tables result={};
 for(unsigned i=0;i<256;++i){u32 c=i;for(unsigned bit=0;bit<8;++bit)c=(c>>1)^((0U-(c&1))&0xedb88320U);result.value[0][i]=c;}
 for(unsigned level=1;level<4;++level)for(unsigned i=0;i<256;++i){u32 c=result.value[level-1][i];result.value[level][i]=(c>>8)^result.value[0][c&255];}
 return result;
}
static constexpr Tables table=makeTables();
static inline u32 step(u32 crc,u32 input){
 crc^=input;
 return table.value[3][crc&255]^table.value[2][(crc>>8)&255]^table.value[1][(crc>>16)&255]^table.value[0][crc>>24];
}
extern "C" __attribute__((noinline)) u32 crc32_le(u32 crc,const void *input,unsigned long length){
 if(!length)return crc;
 const auto *bytes=static_cast<const u8 *>(input);const unsigned long groups=length/16;
 for(unsigned long index=0;index<groups;++index){
  u64 low,high;__builtin_memcpy(&low,bytes+index*16,sizeof(low));__builtin_memcpy(&high,bytes+index*16+8,sizeof(high));
  crc=step(crc,u32(low));crc=step(crc,u32(low>>32));
  crc=step(crc,u32(high));crc=step(crc,u32(high>>32));
 }
 bytes+=groups*16;unsigned tail=length&15;
 if(tail>=8){u64 word;__builtin_memcpy(&word,bytes,sizeof(word));crc=step(crc,u32(word));crc=step(crc,u32(word>>32));bytes+=8;tail-=8;}
 if(tail>=4){u32 word;__builtin_memcpy(&word,bytes,sizeof(word));crc=step(crc,word);bytes+=4;tail-=4;}
 if(tail>0)crc=(crc>>8)^table.value[0][(crc^bytes[0])&255];
 if(tail>1)crc=(crc>>8)^table.value[0][(crc^bytes[1])&255];
 if(tail>2)crc=(crc>>8)^table.value[0][(crc^bytes[2])&255];
 return crc;
}
