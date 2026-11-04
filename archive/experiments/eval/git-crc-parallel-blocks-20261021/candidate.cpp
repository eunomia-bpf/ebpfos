// SPDX-License-Identifier: GPL-2.0-only
// Full CRC export: independent halves reduce each block's serial dependency.
#include "api.h"
struct Tables { u32 value[8][256]; };
constexpr Tables makeTables(){
 Tables result={};
 for(unsigned i=0;i<256;++i){u32 c=i;for(unsigned bit=0;bit<8;++bit)c=(c>>1)^((0U-(c&1))&0xedb88320U);result.value[0][i]=c;}
 for(unsigned level=1;level<4;++level)for(unsigned i=0;i<256;++i){u32 c=result.value[level-1][i];result.value[level][i]=(c>>8)^result.value[0][c&255];}
 for(unsigned position=0;position<4;++position)for(unsigned i=0;i<256;++i){
  u32 c=u32(i)<<(position*8);
  for(unsigned word=0;word<16;++word)c=result.value[3][c&255]^result.value[2][(c>>8)&255]^result.value[1][(c>>16)&255]^result.value[0][c>>24];
  result.value[4+position][i]=c;
 }
 return result;
}
static constexpr Tables table=makeTables();
static inline u32 update(u32 crc,const u8 *bytes){
 u32 word;__builtin_memcpy(&word,bytes,4);crc^=word;
 return table.value[3][crc&255]^table.value[2][(crc>>8)&255]^table.value[1][(crc>>16)&255]^table.value[0][crc>>24];
}
extern "C" __attribute__((noinline)) u32 crc32_le(u32 crc,const void *input,unsigned long length){
 const auto *bytes=static_cast<const u8 *>(input);
 const unsigned long blocks=length/128;
 for(unsigned long block=0;block<blocks;++block){
  const auto *start=bytes+block*128;u32 right=0;
  for(unsigned word=0;word<16;++word){crc=update(crc,start+word*4);right=update(right,start+64+word*4);}
  crc=table.value[4][crc&255]^table.value[5][(crc>>8)&255]^table.value[6][(crc>>16)&255]^table.value[7][crc>>24]^right;
 }
 const unsigned long remaining=length&127;
 // Preserve NULL/zero semantics without arithmetic on a null pointer.
 if(!length)return crc;
 bytes+=blocks*128;
 const unsigned long words=remaining/4;
 for(unsigned long word=0;word<words;++word)crc=update(crc,bytes+word*4);
 bytes+=words*4;const unsigned tail=remaining&3;
 if(tail>0)crc=(crc>>8)^table.value[0][(crc^bytes[0])&255];
 if(tail>1)crc=(crc>>8)^table.value[0][(crc^bytes[1])&255];
 if(tail>2)crc=(crc>>8)^table.value[0][(crc^bytes[2])&255];
 return crc;
}
