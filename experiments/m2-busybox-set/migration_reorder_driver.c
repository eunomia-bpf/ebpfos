// SPDX-License-Identifier: GPL-2.0-only
// Private pure-reorder migration prerequisite, not a switching runtime.
#include "layout.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request { unsigned int function,seed; unsigned long long state[40]; };
_Static_assert(GM_OLD_SIZE==8 && GM_NEW_SIZE==8,"canonical minmax_sample extent");
_Static_assert(GM_OBSERVED_SIZE==4 && GM_OBSERVED_OLD_OFFSET==0 && GM_OBSERVED_OFFSET==4,
    "source t and v are swapped, with neither added nor removed");
static unsigned char original(unsigned seed,unsigned byte) {
  return (unsigned char)((seed*37u+byte*13u)^(seed>>3));
}
SEC("syscall") int migration_closure_driver(struct request *request) {
  unsigned long long storage[30];unsigned char *bytes=(void *)storage;
  unsigned seed=request->seed,mode=seed%12,to=16;unsigned long from_size=8,to_size=8;
  for(unsigned i=0;i<sizeof(storage);++i)bytes[i]=original(seed,i);
  int forward=gm_migrate_generated(bytes+16,8,bytes+96,8);
  // 384 complete forward snapshots and 384 current-state reverse snapshots.
  // Independent bytewise specification lives in the report, outside the body.
  unsigned phase=seed/384;
  if(!phase) {
    for(unsigned i=0;i<40;++i)request->state[i]=0;
    for(unsigned i=0;i<30;++i)request->state[i]=storage[i];
    request->state[30]=mode;request->state[31]=16;request->state[32]=96;
    request->state[33]=8;request->state[34]=8;request->state[37]=(unsigned)forward;
    return forward;
  }
  for(unsigned i=0;i<8;++i)bytes[96+i]^=(unsigned char)(0x5au+seed+i*3u);
  int result;
  switch(mode) {
  case 1:from_size--;result=gm_migrate_reverse_generated(bytes+96,7,bytes+16,8);break;
  case 2:to_size--;result=gm_migrate_reverse_generated(bytes+96,8,bytes+16,7);break;
  case 3:result=gm_migrate_reverse_generated(0,8,bytes+16,8);break;
  case 4:result=gm_migrate_reverse_generated(bytes+96,8,0,8);break;
  case 5:to=96;result=gm_migrate_reverse_generated(bytes+96,8,bytes+96,8);break;
  case 6:to=97;result=gm_migrate_reverse_generated(bytes+96,8,bytes+97,8);break;
  case 7:to=95;result=gm_migrate_reverse_generated(bytes+96,8,bytes+95,8);break;
  case 8:to=104;result=gm_migrate_reverse_generated(bytes+96,8,bytes+104,8);break;
  case 9:to=88;result=gm_migrate_reverse_generated(bytes+96,8,bytes+88,8);break;
  case 10:to=105;result=gm_migrate_reverse_generated(bytes+96,8,bytes+105,8);break;
  case 11:to=87;result=gm_migrate_reverse_generated(bytes+96,8,bytes+87,8);break;
  default:result=gm_migrate_reverse_generated(bytes+96,8,bytes+16,8);break;
  }
  int expected_result=mode>=1 && mode<=7?-22:0;
  unsigned differences=forward!=0 || result!=expected_result;
  // The report checks all returned bytes against an independent specification.
  for(unsigned i=0;i<40;++i)request->state[i]=0;
  for(unsigned i=0;i<30;++i)request->state[i]=storage[i];
  request->state[30]=mode;request->state[31]=96;request->state[32]=to;
  request->state[33]=from_size;request->state[34]=to_size;
  request->state[35]=(unsigned)expected_result;request->state[36]=differences;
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
