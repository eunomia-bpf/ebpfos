// SPDX-License-Identifier: GPL-2.0-only
// Private integer-width migration prerequisite; no component switching runtime.
#include "layout.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned int function,seed;unsigned long long state[40];};
_Static_assert(GM_OLD_SIZE==8 && GM_NEW_SIZE==16,"canonical minmax_sample widening");
_Static_assert(GM_OBSERVED_SIZE==4 && GM_OBSERVED_NEW_SIZE==8 &&
    GM_OBSERVED_OLD_OFFSET==0 && GM_OBSERVED_OFFSET==0,"t is widened at offset zero");
static unsigned char original(unsigned seed,unsigned byte) {
  return (unsigned char)((seed*37u+byte*13u)^(seed>>3));
}
SEC("syscall") int migration_closure_driver(struct request *request) {
  unsigned long long storage[30];unsigned char *bytes=(void *)storage;
  unsigned seed=request->seed,mode=seed%12,to=16,phase=seed/384;
  unsigned long from_size=16,to_size=8;
  for(unsigned i=0;i<sizeof(storage);++i)bytes[i]=original(seed,i);
  int forward=gm_migrate_generated(bytes+16,8,bytes+96,16);
  int result=forward,expected=0;
  if(phase) {
    unsigned long long t=*(unsigned long long *)(bytes+96),v=*(unsigned long long *)(bytes+104);
    t^=0x5a000000u+seed*17u;v^=0xa7000000u+seed*31u;
    unsigned kind=(seed/12)%4;
    if(kind==1) {t=0;v=0xffffffffu;}
    if(kind==2)t|=1ull<<40;
    if(kind==3)v|=1ull<<40;
    *(unsigned long long *)(bytes+96)=t;*(unsigned long long *)(bytes+104)=v;
    switch(mode) {
    case 1:from_size--;result=gm_migrate_reverse_generated(bytes+96,15,bytes+16,8);break;
    case 2:to_size--;result=gm_migrate_reverse_generated(bytes+96,16,bytes+16,7);break;
    case 3:result=gm_migrate_reverse_generated(0,16,bytes+16,8);break;
    case 4:result=gm_migrate_reverse_generated(bytes+96,16,0,8);break;
    case 5:to=96;result=gm_migrate_reverse_generated(bytes+96,16,bytes+96,8);break;
    case 6:to=97;result=gm_migrate_reverse_generated(bytes+96,16,bytes+97,8);break;
    case 7:to=95;result=gm_migrate_reverse_generated(bytes+96,16,bytes+95,8);break;
    case 8:to=112;result=gm_migrate_reverse_generated(bytes+96,16,bytes+112,8);break;
    case 9:to=88;result=gm_migrate_reverse_generated(bytes+96,16,bytes+88,8);break;
    case 10:to=113;result=gm_migrate_reverse_generated(bytes+96,16,bytes+113,8);break;
    case 11:to=87;result=gm_migrate_reverse_generated(bytes+96,16,bytes+87,8);break;
    default:result=gm_migrate_reverse_generated(bytes+96,16,bytes+16,8);break;
    }
    expected=(mode>=1 && mode<=7) || kind>=2?-22:0;
  }
  for(unsigned i=0;i<40;++i)request->state[i]=0;
  for(unsigned i=0;i<30;++i)request->state[i]=storage[i];
  request->state[30]=mode;request->state[31]=phase?96:16;request->state[32]=phase?to:96;
  request->state[33]=phase?from_size:8;request->state[34]=phase?to_size:16;
  request->state[35]=(unsigned)expected;request->state[36]=result!=expected;
  request->state[37]=(unsigned)forward;request->state[39]=phase;
  return result;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
int main(void) {
  for(unsigned seed=0;seed<768;++seed) {
    struct request request={.seed=seed};
    printf("CASE 0 %u %u\n",seed,(unsigned)migration_closure_driver(&request));
    printf("STATE 0 %u",seed);
    for(unsigned i=0;i<40;++i)printf(" %016llx",request.state[i]);
    putchar('\n');if(request.state[36])return 1;
  }
  return 0;
}
#endif
