/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");
#define BRANCH(type,suffix,name) \
static __attribute__((always_inline)) inline unsigned name(type value,type index) { \
 asm goto volatile("test" suffix " %0,%0; js %l[negative]; jz %l[zero]; bt" suffix " %1,%0; jc %l[set]" \
     : : "r"(value),"r"(index) : "memory","cc" : negative,zero,set); \
 return 99; \
 negative: return 11; \
 zero: return 22; \
 set: return 33; \
}
BRANCH(unsigned,"l",choose32)
BRANCH(unsigned long,"q",choose64)
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511;
 unsigned long value=seed==0?0:seed==1?~0UL:seed<66?1UL<<(seed-2):
     (seed*0x9e3779b97f4a7c15UL)^0xdeadbeef071a3579UL;
 unsigned long index=seed%4==0?seed:seed%4==1?~(unsigned long)seed:seed%4==2?63:1UL<<63;
 unsigned result=request->function?choose64(value,index):choose32(value,index);
 closure_answer.result=result;closure_answer.untouched=0;
 closure_answer.values[0]=value;closure_answer.values[1]=index;
 closure_answer.values[2]=result;closure_answer.values[3]=0;
 return 0;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
int main(void) {
 for (unsigned function=0;function<2;++function) for (unsigned seed=0;seed<512;++seed) {
  struct request request={function,seed};write_closure_driver(&request);
  printf("CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,
   closure_answer.result,closure_answer.untouched,closure_answer.values[0],
   closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
 }
 return 0;
}
#endif
