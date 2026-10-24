// SPDX-License-Identifier: GPL-2.0-only
#include "api.h"
#include <cstdio>
#include <initializer_list>
#include <sys/mman.h>
#include <unistd.h>
#include <zlib.h>
extern "C" u32 wk_crc_candidate(u32,const void *,unsigned long);
int main(){
 u8 input[8200];for(unsigned i=0;i<sizeof(input);++i)input[i]=u8(i*37);
 unsigned long long cases=0;u32 random=0x12345678;
 auto check=[&](u32 seed,const u8 *bytes,unsigned length){
  u32 original=crc32_le(seed,bytes,length),candidate=wk_crc_candidate(seed,bytes,length);++cases;
  return original==candidate &&(!bytes || candidate==~u32(crc32(~seed,bytes,length)));
 };
 for(u32 seed:{0U,1U,0x80000000U,0xffffffffU})if(!check(seed,nullptr,0))return 1;
 for(unsigned offset=0;offset<8;++offset)for(u32 seed:{0U,1U,0x80000000U,0xffffffffU})for(unsigned length=0;length<32;++length)if(!check(seed,input+offset,length))return 2;
 for(unsigned byte=0;byte<256;++byte)for(unsigned offset=0;offset<8;++offset)for(u32 seed:{0U,1U,0x80000000U,0xffffffffU}){input[offset]=byte;if(!check(seed,input+offset,1))return 3;}
 for(unsigned repeat=0;repeat<64;++repeat){
  for(auto &byte:input){random^=random<<13;random^=random>>17;random^=random<<5;byte=u8(random);}
  for(unsigned offset=0;offset<8;++offset){
   for(unsigned length=0;length<=16;++length)if(!check(random,input+offset,length))return 4;
   for(unsigned length:{31U,32U,63U,64U,65U,127U,128U,129U,255U,256U,257U,4095U,4096U,8191U,8192U})if(!check(random,input+offset,length))return 4;
  }
 }
 unsigned page=unsigned(sysconf(_SC_PAGESIZE));auto *guard=static_cast<u8 *>(mmap(nullptr,page*2,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0));
 if(guard==MAP_FAILED || mprotect(guard+page,page,PROT_NONE))return 5;
 for(unsigned i=0;i<page;++i)guard[i]=u8(i*19);
 for(unsigned length=0;length<32;++length)for(u32 seed:{0U,1U,0x80000000U,0xffffffffU})if(!check(seed,guard+page-length,length))return 6;
 for(unsigned length:{64U,65U,127U,128U,129U,255U,256U,257U,4096U})for(u32 seed:{0U,1U,0x80000000U,0xffffffffU})if(!check(seed,guard+page-length,length))return 6;
 if(munmap(guard,page*2))return 7;
 std::printf("cases,errors,unaligned_offsets,guard_endings,null_zero_cases\n%llu,0,8,164,4\n",cases);
 return cases==25768?0:8;
}
