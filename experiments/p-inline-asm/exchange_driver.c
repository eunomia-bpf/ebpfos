/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");
struct counters32 {unsigned words[4];};
struct counters64 {unsigned long words[4];};
struct counters32 counter32 SEC(".bss.counter32");
struct counters64 counter64 SEC(".bss.counter64");
#define DEFINE(name,type,suffix,scale,record,width) \
static __attribute__((noinline)) void name(unsigned seed) { \
 type initial=(type)(seed*0x9e3779b97f4a7c15UL); \
 if(seed==0)initial=0;else if(seed==1)initial=~(type)0; \
 else if(seed==2)initial=((type)1<<(width-1))-1;else if(seed==3)initial=(type)1<<(width-1); \
 unsigned selected=(seed&1)+1; \
 record.words[0]=(type)0xa57;record.words[1]=initial; \
 record.words[2]=initial;record.words[3]=(type)0xb9; \
 type *address;unsigned long index=seed&1; \
 asm("leaq (%1,%2," scale "),%0" : "=r"(address) : "r"(&record.words[1]),"r"(index)); \
 type first=(type)(seed*0x71a5b309837feeadUL+1),wanted=first; \
 type second=~initial; \
 asm volatile("xchg" suffix " %0,%1" : "+r"(first),"+m"(*address) : : "memory"); \
 type intermediate=record.words[selected]; \
 asm volatile("lock; xchg" suffix " %0,%1" : "+r"(second),"+m"(*address) : : "memory"); \
 closure_answer.result=0;closure_answer.untouched=first!=initial || second!=wanted || \
  intermediate!=wanted || record.words[selected]!=(type)~initial || \
  record.words[selected^3]!=initial || record.words[0]!=(type)0xa57 || record.words[3]!=(type)0xb9; \
 closure_answer.values[0]=first;closure_answer.values[1]=second; \
 closure_answer.values[2]=record.words[selected];closure_answer.values[3]=intermediate; \
}
DEFINE(update32,unsigned,"l","4",counter32,32)
DEFINE(update64,unsigned long,"q","8",counter64,64)
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511;
 if(request->function)update64(seed);else update32(seed);
 return 0;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
int main(void) {
 for(unsigned function=0;function<2;++function)for(unsigned seed=0;seed<512;++seed) {
  struct request request={function,seed};write_closure_driver(&request);
  printf("CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,closure_answer.result,
   closure_answer.untouched,closure_answer.values[0],closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
 }
 return 0;
}
#endif
