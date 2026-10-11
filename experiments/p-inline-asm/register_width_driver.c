/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");

SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511;
 unsigned long full=seed<64?1UL<<seed:seed<128?~(1UL<<(seed-64)):
     (seed*0x9e3779b97f4a7c15UL)^0xdeadbeef071a3579UL;
 unsigned long other=request->function?~full:1;
 unsigned low=(unsigned)full;
 unsigned long direct,narrow,sum=full,zero_shift=full;
 asm("movq %1,%0; notq %0" : "=r"(direct) : "r"(full) : "cc");
 asm("movl %k1,%k0; notq %0" : "=r"(narrow) : "r"(low) : "cc");
 asm("addl %k2,%k0; notq %0" : "=r"(sum) : "0"(sum),"r"(other) : "cc");
 asm("shrl $32,%k0; notq %0" : "=r"(zero_shift) : "0"(zero_shift) : "cc");
 closure_answer.values[0]=direct;closure_answer.values[1]=narrow;
 closure_answer.values[2]=sum;closure_answer.values[3]=zero_shift;
 closure_answer.result=0;
 closure_answer.untouched=direct!=~full || narrow!=~(unsigned long)low ||
     sum!=~(unsigned long)(unsigned)(low+(unsigned)other) ||
     zero_shift!=~(unsigned long)low;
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
