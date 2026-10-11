/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");
unsigned char progress_bytes[40];
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511;
 for(unsigned i=0;i<40;++i) progress_bytes[i]=0xa5;
 unsigned long count=seed&31,limit=request->function?seed>>4:32;
 unsigned long original=count;
 unsigned char *pointer=progress_bytes+4;
 unsigned value=(seed*71)^0x3e;
 asm volatile("call progress_transfer" : "+c"(count),"+D"(pointer),"+d"(limit)
     : "a"(value) : "memory","cc");
 unsigned long hash=0;
 for(unsigned i=0;i<40;++i) hash=hash*131+progress_bytes[i];
 closure_answer.result=0;
 closure_answer.untouched=(pointer!=progress_bytes+4+original-count);
 closure_answer.values[0]=count;
 closure_answer.values[1]=pointer-progress_bytes;
 closure_answer.values[2]=limit;
 closure_answer.values[3]=hash;
 return 0;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
int main(void) {
 for(unsigned function=0;function<2;++function) for(unsigned seed=0;seed<512;++seed) {
  struct request request={function,seed};write_closure_driver(&request);
  printf("CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,
   closure_answer.result,closure_answer.untouched,closure_answer.values[0],
   closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
 }
 return 0;
}
#endif
