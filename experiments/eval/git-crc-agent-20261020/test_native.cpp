// SPDX-License-Identifier: GPL-2.0-only
#include "api.h"
#include <cstdio>
#include <initializer_list>
#include <zlib.h>
extern "C" u32 wk_crc_candidate(u32,const void *,unsigned long);
int main(){
 u8 input[8192];u32 random=0x12345678;unsigned long long cases=0;
 auto check=[&](u32 seed,unsigned length){u32 a=crc32_le(seed,input,length),b=wk_crc_candidate(seed,input,length),c=~u32(crc32(~seed,input,length));++cases;return a==b&&b==c;};
 for(unsigned byte=0;byte<256;++byte)for(u32 seed:{0U,1U,0x80000000U,0xffffffffU}){input[0]=byte;if(!check(seed,1))return 1;}
 for(unsigned repeat=0;repeat<64;++repeat){for(auto &byte:input){random^=random<<13;random^=random>>17;random^=random<<5;byte=random;}
  for(unsigned length=0;length<=16;++length)if(!check(random,length))return 2;
  for(unsigned length:{31U,32U,63U,64U,255U,256U,8191U,8192U})if(!check(random,length))return 2;
 }
 printf("cases,errors\n%llu,0\n",cases);return 0;
}
