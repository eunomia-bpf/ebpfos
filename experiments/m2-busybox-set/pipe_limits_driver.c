/* SPDX-License-Identifier: GPL-2.0-only */
/* Private source globals; no native pipe object or native source call. */
#include "types.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
_Static_assert(sizeof(unsigned long)==8,"source unsigned-long ABI");
extern unsigned long pipe_user_pages_soft,pipe_user_pages_hard;
extern _Bool too_many_pipe_buffers_soft(unsigned long);
extern _Bool too_many_pipe_buffers_hard(unsigned long);
struct request { unsigned int function,seed; unsigned long state[40]; };

static void input(unsigned int seed,unsigned long *limit,unsigned long *usage)
{
  unsigned int shift=(seed>>3)&63;
  unsigned long power=1UL<<shift;
  *limit=power;
  if (seed&512) {
    *limit=~power;
    switch (shift) {
    case 0: *limit=0; break;
    case 1: *limit=~0UL; break;
    case 2: *limit=4096; break;
    case 3: *limit=0xffffffffUL; break;
    }
  }
  switch (seed&7) {
  case 0: *usage=0; break;
  case 1: *usage=*limit; break;
  case 2: *usage=*limit-1; break;
  case 3: *usage=*limit+1; break;
  case 4: *usage=~0UL; break;
  case 5: *usage=power; break;
  case 6: *usage=1UL<<63; break;
  default: *usage=0x100000000UL; break;
  }
}

SEC("syscall") int pipe_limits_driver(struct request *request)
{
  unsigned int seed=request->seed&1023,mode=request->function;
  if (mode>1) return 2;
  unsigned long limit,usage;
  input(seed,&limit,&usage);
  unsigned long other=~limit;
  pipe_user_pages_soft=mode ? other : limit;
  pipe_user_pages_hard=mode ? limit : other;
  unsigned long soft=pipe_user_pages_soft,hard=pipe_user_pages_hard;
  int result=mode ? too_many_pipe_buffers_hard(usage) : too_many_pipe_buffers_soft(usage);
#pragma clang loop unroll(full)
  for (unsigned int i=0;i<40;++i) request->state[i]=0;
  request->state[0]=limit; request->state[1]=usage;
  request->state[2]=soft; request->state[3]=hard;
  request->state[4]=pipe_user_pages_soft; request->state[5]=pipe_user_pages_hard;
  request->state[6]=result;
  return result;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
int main(void)
{
  for (unsigned int function=0;function<2;++function)
    for (unsigned int seed=0;seed<1024;++seed) {
      struct request request={.function=function,.seed=seed};
      unsigned long limit,usage; input(seed,&limit,&usage);
      int result=pipe_limits_driver(&request);
      if (result!=(limit!=0 && usage>limit) ||
          request.state[2]!=request.state[4] || request.state[3]!=request.state[5]) return 1;
      printf("CASE %u %u %d\n",function,seed,result);
      printf("STATE %u %u",function,seed);
      for (unsigned int i=0;i<40;++i) printf(" %016lx",request.state[i]);
      putchar('\n');
    }
  return 0;
}
#endif
