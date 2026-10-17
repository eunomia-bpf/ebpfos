// SPDX-License-Identifier: GPL-2.0-only
#include <cstdint>
#include <cstdio>
#include <csignal>
#include <initializer_list>
#include <unistd.h>
#include <sys/mman.h>
#include <sys/wait.h>
using u64=uint64_t;using u32=uint32_t;
#include "../../../../../kernel/include/vdso/math64.h"
extern "C" u32 saved_div_original(u64,u32,u64*),saved_div_collapse(u64,u32,u64*),saved_div_bad(u64,u32,u64*);
extern "C" __attribute__((noinline)) u32 source_div(u64 n,u32 d,u64 *r){return __iter_div_u64_rem(n,d,r);}
static u64 seed=0x8c137fc490523164ULL;
static u64 word(){seed^=seed<<13;seed^=seed>>7;seed^=seed<<17;return seed;}
int main() {
 puts("id,kind,dividend,divisor,expected_q,expected_r,source_ran,source_q,source_r,saved_q,saved_r,collapsed_q,collapsed_r,bad_q,bad_r,mismatches,bad_mismatch,canary_error");
 unsigned long id=0;unsigned errors=0;
 auto check=[&](const char *kind,u64 n,u32 d,bool runSource) {
  u32 eq=u32(n/d);u64 er=n%d,canary=0x3675829164328715ULL;
  struct Output {u64 before,value,after;} src{canary,canary,canary},old=src,collapsed=src,bad=src;
  u32 sq=0,oq=0;if(runSource){sq=source_div(n,d,&src.value);oq=saved_div_original(n,d,&old.value);}
  auto cq=saved_div_collapse(n,d,&collapsed.value),bq=saved_div_bad(n,d,&bad.value);
  unsigned mismatch=(cq!=eq||collapsed.value!=er)+(runSource&& (sq!=eq||src.value!=er))+(runSource&&(oq!=eq||old.value!=er));
  unsigned scribble=src.before!=canary||src.after!=canary||old.before!=canary||old.after!=canary||collapsed.before!=canary||collapsed.after!=canary||bad.before!=canary||bad.after!=canary;
  errors+=mismatch+scribble;
  printf("%lu,%s,%llu,%u,%u,%llu,%u,%u,%llu,%u,%llu,%u,%llu,%u,%llu,%u,%u,%u\n",id++,kind,(unsigned long long)n,d,eq,(unsigned long long)er,unsigned(runSource),sq,(unsigned long long)src.value,oq,(unsigned long long)old.value,cq,(unsigned long long)collapsed.value,bq,(unsigned long long)bad.value,mismatch,unsigned(bq!=eq||bad.value!=er),scribble);
 };
 for(u64 n=0;n<256;n++)for(u32 d=1;d<256;d++)check("u8-grid",n,d,true);
 const u32 divisors[]={1,2,3,7,255,256,65535,65536,0x7fffffff,0x80000000,0xfffffffe,0xffffffff};
 const u64 qs[]={0,1,2,63,64,255,256,4095,4096};
 for(auto d:divisors)for(auto q:qs)for(u64 r:{u64(0),u64(d/2),u64(d-1)})check("bounded-width",q*d+r,d,true);
 for(unsigned i=0;i<8192;i++){u32 d=u32(word())|1;u64 q=word()%4097,r=word()%d;check("bounded-random",q*d+r,d,true);}
 const u64 large[]={0xffffffffULL,0x100000000ULL,0x100000001ULL,0x1ffffffffULL,0xffffffffffffffffULL};
 for(auto d:divisors)for(auto n:large)check("wide-quotient",n,d,n/d<=4096);
 for(unsigned i=0;i<4096;i++){u32 d=u32(word())|1;u64 n=word();check("random-u64",n,d,n/d<=4096);}
 FILE *z=fopen("/output/zero.csv","w");if(!z)return 2;
 fprintf(z,"function,dividend,divisor,watchdog_ms,completed,output_changed,status\n");
 using Fn=u32(*)(u64,u32,u64*);const Fn functions[]={source_div,saved_div_original,saved_div_collapse};const char *names[]={"source","saved","collapse"};
 for(unsigned i=0;i<3;i++)for(u64 n:{u64(0),u64(17),UINT64_MAX}) {
  auto *r=(volatile u64*)mmap(nullptr,4096,PROT_READ|PROT_WRITE,MAP_SHARED|MAP_ANONYMOUS,-1,0);if(r==MAP_FAILED)return 3;*r=0x8716459327891273ULL;
  auto pid=fork();if(pid<0)return 4;if(!pid){functions[i](n,0,const_cast<u64*>(r));_exit(0);}
  usleep(100000);int status=0;bool completed=waitpid(pid,&status,WNOHANG)==pid;
  if(!completed){kill(pid,SIGKILL);if(waitpid(pid,&status,0)!=pid)return 5;}
  bool changed=*r!=0x8716459327891273ULL;errors+=completed||changed;
  fprintf(z,"%s,%llu,0,100,%u,%u,%d\n",names[i],(unsigned long long)n,unsigned(completed),unsigned(changed),status);munmap(const_cast<u64*>(r),4096);
 }
 fclose(z);fprintf(stderr,"cases=%lu errors=%u zero_controls=9\n",id,errors);return errors?1:0;
}
