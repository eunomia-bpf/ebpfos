/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");
extern unsigned cfg32(unsigned,unsigned);
extern unsigned long cfg64(unsigned long,unsigned long);
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511;
 unsigned long a=seed==0?0:seed==1?~0UL:seed<66?1UL<<(seed-2):
     seed*0x9e3779b97f4a7c15UL;
 unsigned long b=seed%4==0?a:seed%4==1?~a:seed%4==2?1:0;
 closure_answer.values[0]=request->function?cfg64(a,b):cfg32(a,b);
 closure_answer.values[1]=request->function?cfg64(b,a):cfg32(b,a);
 closure_answer.values[2]=a;closure_answer.values[3]=b;
 closure_answer.result=0;closure_answer.untouched=0;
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
