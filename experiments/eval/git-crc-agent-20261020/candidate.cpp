// SPDX-License-Identifier: GPL-2.0-only
// A complete source variant: process four bytes per loop iteration.
#include "api.h"
struct Tables {
 u32 value[4][256];
};
constexpr Tables makeTables(){
 Tables result={};
 for(unsigned i=0;i<256;++i){u32 c=i;for(unsigned bit=0;bit<8;++bit)c=(c>>1)^((0U-(c&1))&0xedb88320U);result.value[0][i]=c;}
 for(unsigned level=1;level<4;++level)for(unsigned i=0;i<256;++i){u32 c=result.value[level-1][i];result.value[level][i]=(c>>8)^result.value[0][c&255];}
 return result;
}
static constexpr Tables table=makeTables();
extern "C" __attribute__((noinline)) u32 crc32_le(u32 crc,const void *input,unsigned long length){
 const auto *bytes=static_cast<const u8 *>(input);
 const unsigned long chunks=length/4;
 for(unsigned long index=0;index<chunks;++index){
  const auto *word=bytes+index*4;
  crc^=u32(word[0])|(u32(word[1])<<8)|(u32(word[2])<<16)|(u32(word[3])<<24);
  crc=table.value[3][crc&255]^table.value[2][(crc>>8)&255]^table.value[1][(crc>>16)&255]^table.value[0][crc>>24];
 }
 bytes+=chunks*4;unsigned tail=length&3;
 if(tail>0)crc=(crc>>8)^table.value[0][(crc^bytes[0])&255];
 if(tail>1)crc=(crc>>8)^table.value[0][(crc^bytes[1])&255];
 if(tail>2)crc=(crc>>8)^table.value[0][(crc^bytes[2])&255];
 return crc;
}
