/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");
#define COMPUTE(type,suffix) do { \
 type memory[3]={(type)value,0,0},sum=(type)(value^0xa9e17c5UL),observed; \
 asm volatile("add" suffix " %9,%0; mov" suffix " %0,%7; mov" suffix " $-1,%8; mov" suffix " %7,%1" \
  : "+r"(sum),"=r"(observed),"=@ccc"(carry),"=@cco"(overflow),"=@cce"(zero),"=@ccs"(sign),"=@ccp"(parity), \
    "=m"(memory[1]),"=m"(memory[2]) : "r"((type)value) : "memory"); \
 closure_answer.values[0]=sum; \
 closure_answer.values[1]=carry|(overflow<<1)|(zero<<2)|(sign<<3)|(parity<<4); \
 closure_answer.values[2]=observed; \
 closure_answer.values[3]=(unsigned long)memory[0]^memory[1]^memory[2]; \
} while(0)
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&255;
 unsigned long value=seed==0?0:seed==1?~0UL:seed<66?1UL<<(seed-2):
     (seed*0x9e3779b97f4a7c15UL)^0xdeadbeef071a3579UL;
 unsigned char carry,overflow,zero,sign,parity;
 if(request->function) {
  if(request->seed&256) {COMPUTE(unsigned long,"q");}
  else {COMPUTE(unsigned,"l");}
 } else {
  if(request->seed&256) {COMPUTE(unsigned short,"w");}
  else {COMPUTE(unsigned char,"b");}
 }
 closure_answer.result=0;closure_answer.untouched=0;return 0;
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
