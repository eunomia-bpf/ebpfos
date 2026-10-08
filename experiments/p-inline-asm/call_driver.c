/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");
extern unsigned long saved_call(unsigned long);
register unsigned long call_stack __asm__("rsp");
__attribute__((noinline)) void call_effect(void) {
 closure_answer.values[2]+=0x9e3779b97f4a7c15UL;
 closure_answer.values[3]^=closure_answer.values[2];
}
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511;
 unsigned long value=seed==0?0:seed==1?~0UL:seed<66?1UL<<(seed-2):
     (seed*0x9e3779b97f4a7c15UL)^0xdeadbeef071a3579UL;
 closure_answer.values[0]=value;closure_answer.values[1]=0;
 closure_answer.values[2]=value;closure_answer.values[3]=~value;
 if (request->function) {
  asm volatile("call saved_stack_call" : "+r"(call_stack) : : "memory","cc");
  closure_answer.values[1]=value;
 }
 else closure_answer.values[1]=saved_call(value);
 closure_answer.result=0;closure_answer.untouched=0;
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
