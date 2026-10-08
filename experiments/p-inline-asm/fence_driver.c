/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");
extern unsigned long fence_state(unsigned long,unsigned long);
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511;
 unsigned long a=0xfedcba9876540000UL+seed,b=0x0123456789abcdefUL^seed;
 unsigned long c=~a,d=b+seed;
 unsigned char carry,zero,overflow,parity;
 if(!request->function) {
  asm volatile("testq %0,%0; lfence"
   : "+r"(a),"+r"(b),"+r"(c),"+r"(d),
     "=@ccc"(carry),"=@cce"(zero),"=@cco"(overflow),"=@ccp"(parity)
   : : "memory");
 } else {
  /* Independent guests have independent clocks. Only timestamp register
   * widths, preserved inputs and flags are compared; no timing proof. */
  asm volatile("testq %2,%2; lfence; rdtsc"
   : "=a"(a),"=d"(d),"+r"(b),
     "=@ccc"(carry),"=@cce"(zero),"=@cco"(overflow),"=@ccp"(parity)
   : : "memory");
  a>>=32;d>>=32;
 }
 closure_answer.values[0]=a;closure_answer.values[1]=b;
 closure_answer.values[2]=c;closure_answer.values[3]=d;
 closure_answer.result=carry|(zero<<1)|(overflow<<2)|(parity<<3);
 closure_answer.untouched=fence_state(b,c)!=(b+c+1);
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
