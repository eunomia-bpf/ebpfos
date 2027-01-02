// SPDX-License-Identifier: GPL-2.0-only OR MIT
/* One stock timed-loop family; no kernel function replacement. */
#include "bpf_experimental.h"

SEC("syscall") int timed_loop_family(unsigned long *ctx)
{
 unsigned long count=ctx[0],state=ctx[1],done=0;
 if(count>1000000000UL)return 1;
 while(done<count){
  if(!can_loop){ctx[22]=done;ctx[23]=state;return 110;}
  state=(state+done)*13UL^0x123456789abcdefUL;
  ++done;
 }
 ctx[22]=done;ctx[23]=state;return 0;
}
char LICENSE[] SEC("license")="GPL";
