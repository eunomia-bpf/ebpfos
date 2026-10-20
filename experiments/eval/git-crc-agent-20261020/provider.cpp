// SPDX-License-Identifier: GPL-2.0-only
// Public userspace zlib API adapter; no native kernel entry is replaced.
#include "api.h"
#include <bpf/bpf.h>
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <mutex>
#include <sys/mman.h>
#include <unistd.h>
namespace {
std::mutex gate;wk_crc_owner native_owner={},*owner=nullptr;
bool configured=false,compiled=false;int program=-1,map=-1;unsigned expected=1;
unsigned long long calls=0,bytes=0,commands=0;
[[noreturn]] void failed(){fputs("CRC component command failed\n",stderr);_exit(92);}
void configure(){
 if(configured)return;configured=true;const char *mode=getenv("WK_CRC_MODE");compiled=mode&&!strcmp(mode,"compiled");
 if(!compiled){owner=&native_owner;return;}
 const char *p=getenv("WK_CRC_PROGRAM_FD"),*m=getenv("WK_CRC_MAP_FD"),*v=getenv("WK_CRC_VERSION");if(!p||!m||!v)failed();
 program=atoi(p);map=atoi(m);expected=atoi(v);void *memory=mmap(nullptr,12288,PROT_READ|PROT_WRITE,MAP_SHARED,map,0);if(memory==MAP_FAILED)failed();owner=(wk_crc_owner *)memory;
}
unsigned long apply(unsigned long seed,const unsigned char *input,size_t length){
 std::lock_guard<std::mutex> lock(gate);configure();++calls;if(!input)return 0;bytes+=length;u32 crc=~u32(seed);
 while(length){unsigned take=std::min(length,size_t(8192));memcpy(owner->input,input,take);owner->crc=crc;unsigned before=owner->calls;
  if(compiled){wk_crc_request request={take,0};bpf_test_run_opts options={};options.sz=sizeof(options);options.ctx_in=&request;options.ctx_size_in=sizeof(request);if(bpf_prog_test_run_opts(program,&options)||options.retval||request.result!=expected||owner->calls!=before+1||owner->last!=take)failed();crc=owner->crc;}
  else crc=crc32_le(crc,owner->input,take);
  ++commands;input+=take;length-=take;
 }
 return ~crc;
}
__attribute__((destructor)) void receipt(){const char *path=getenv("WK_CRC_RECEIPT");if(path){FILE *f=fopen(path,"w");if(!f)failed();fprintf(f,"compiled,calls,bytes,commands,version\n%u,%llu,%llu,%llu,%u\n",compiled,calls,bytes,commands,expected);fclose(f);}if(compiled&&owner)munmap(owner,12288);}
}
extern "C" unsigned long crc32(unsigned long seed,const unsigned char *input,unsigned length){return apply(seed,input,length);}
extern "C" unsigned long crc32_z(unsigned long seed,const unsigned char *input,size_t length){return apply(seed,input,length);}
