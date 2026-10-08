/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");
unsigned char cache_buffer[128] SEC(".bss.buffer") __attribute__((aligned(64)));
extern unsigned long cache_state(unsigned char *,unsigned long);
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511,offset=seed&31;
 for(unsigned i=0;i<128;++i) cache_buffer[i]=(unsigned char)(seed*17+i*13);
 unsigned char *p=cache_buffer+offset;
 unsigned long a=seed==0?0:seed==1?~0UL:(seed*0x9e3779b97f4a7c15UL);
 unsigned char carry,zero,sign,overflow;
 if(!request->function) {
  asm volatile("testq %1,%1; stc; clflush (%0); clflushopt 1(%0); clwb 2(%0); prefetcht0 3(%0); prefetchw 4(%0)"
   : "+r"(p),"+r"(a),"=@ccc"(carry),"=@cce"(zero),"=@ccs"(sign),"=@cco"(overflow)
   : : "memory");
 } else {
  // Linux's +m cache operand names a byte; the KOperation has the cache
  // effect. The source instruction does not write that byte.
  asm volatile("testq %6,%6; stc; clflush %0; clflushopt %0; clwb %0; prefetcht0 %0; prefetchw %0"
   : "+m"(*p),"=@ccc"(carry),"=@cce"(zero),"=@ccs"(sign),"=@cco"(overflow)
   : "r"(p),"r"(a) : "memory");
 }
 closure_answer.result=carry|(zero<<1)|(sign<<2)|(overflow<<3);
 closure_answer.untouched=p!=cache_buffer+offset;
 closure_answer.values[0]=a;
 // Exercise the same register-word snapshot through inline constraints.
 asm volatile(
  "movq 0(%%rdi),%%rax; movq 8(%%rdi),%%rcx; movq 16(%%rdi),%%rdx; movq 24(%%rdi),%%r8; "
  "movq 32(%%rdi),%%r9; movq 40(%%rdi),%%r10; movq 48(%%rdi),%%r11; movq 56(%%rdi),%%r12; "
  "prefetcht0 3(%%rdi); prefetchw 4(%%rdi); "
  "movq %%rax,16(%%rdi); movq %%rcx,24(%%rdi); movq %%rdx,32(%%rdi); movq %%r8,40(%%rdi); "
  "movq %%r9,48(%%rdi); movq %%r10,56(%%rdi); movq %%r11,64(%%rdi); movq %%r12,72(%%rdi)"
  : : "D"(p) : "rax","rcx","rdx","r8","r9","r10","r11","r12","memory");
 closure_answer.values[1]=cache_state(p,a);
 closure_answer.values[2]=cache_buffer[offset+3]+a+1;
 unsigned long hash=0;
 for(unsigned i=0;i<128;++i) hash=hash*131+cache_buffer[i];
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
