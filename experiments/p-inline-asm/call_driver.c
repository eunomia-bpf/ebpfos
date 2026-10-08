/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");
unsigned long call_cpu_counter SEC(".data..percpu")=7;
unsigned long __per_cpu_offset[8];
extern unsigned long saved_call(unsigned long);
extern unsigned long scalar_call64(unsigned,unsigned long);
extern unsigned scalar_call32(unsigned,unsigned long);
extern unsigned long scalar_call32_extend(unsigned,unsigned long);
extern unsigned long scalar_call_pointer(unsigned long *,unsigned);
extern unsigned long scalar_tail64(unsigned,unsigned long);
extern unsigned scalar_tail32(unsigned,unsigned long);
register unsigned long call_stack __asm__("rsp");
__attribute__((noinline)) void call_effect(void) {
 closure_answer.values[2]+=0x9e3779b97f4a7c15UL;
 closure_answer.values[3]^=closure_answer.values[2];
}
__attribute__((noinline)) unsigned long call_scalar64(unsigned x,unsigned long y) {
 closure_answer.values[2]+=x;
 return (y^0xa47de725689bc301UL)+x;
}
__attribute__((noinline)) unsigned call_scalar32(unsigned x,unsigned long y) {
 closure_answer.values[3]^=y;
 return (x^0xed751b23U)+(unsigned)(y>>32);
}
__attribute__((noinline)) unsigned long call_scalar_pointer(unsigned long *p,unsigned x) {
 if (!p) return 0;
 *p^=x;
 return *p;
}
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511;
 unsigned long value=seed==0?0:seed==1?~0UL:seed<66?1UL<<(seed-2):
     (seed*0x9e3779b97f4a7c15UL)^0xdeadbeef071a3579UL;
 closure_answer.values[0]=value;closure_answer.values[1]=0;
 closure_answer.values[2]=value;closure_answer.values[3]=~value;
 asm volatile("incq %%gs:%0" : "+m"(call_cpu_counter) : : "cc");
 unsigned long entered;
 asm volatile("movq %%gs:%1,%0" : "=r"(entered) : "m"(call_cpu_counter));
 // The source C hint preserves DF before both file-bound and MC calls.
 // It remains a hint in the native oracle; no memory value is substituted.
 __builtin_prefetch(&closure_answer.values[2],0,3);
 if (request->function) {
  asm volatile("call saved_stack_call" : "+r"(call_stack) : : "memory","cc");
  closure_answer.values[1]=value;
 }
 else closure_answer.values[1]=saved_call(value);
 unsigned x=(unsigned)(value>>32)^seed;
 closure_answer.values[0]^=scalar_call64(x,value);
 closure_answer.values[1]^=scalar_call32(x,value);
 closure_answer.values[1]^=scalar_call32_extend(x+1,~value);
 closure_answer.values[0]^=scalar_call_pointer(&closure_answer.values[2],x);
 closure_answer.values[0]^=scalar_tail64(x,value);
 closure_answer.values[1]^=scalar_tail32(x,~value);
 // Exercise the same MC CALL rule at an inline-asm site as well as file
 // bodies. Both the source C arguments and result are explicit constraints.
 unsigned long inline_result;
 asm volatile("call call_scalar64" : "=a"(inline_result) : "D"(x),"S"(value)
              : "rcx","rdx","r8","r9","r10","r11","memory","cc");
 closure_answer.values[0]^=inline_result;
 asm volatile("decq %%gs:%0" : "+m"(call_cpu_counter) : : "cc");
 unsigned long counter;
 asm volatile("movq %%gs:%1,%0" : "=r"(counter) : "m"(call_cpu_counter));
 closure_answer.result=0;closure_answer.untouched=(entered!=8)||(counter!=7);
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
