/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");
#ifdef INLINE_CALL_ALTERNATIVES
#define CALLER_TEMPLATE(leaf,replacement) \
 "1: call " leaf "\n.skip 10,0x90\n2:\n" \
 ".pushsection .altinstr_replacement,\"ax\"\n" \
 "4: " replacement "\n5:\n.popsection\n" \
 ".pushsection .altinstructions,\"a\"\n" \
 ".long 1b-.,4b-.,112\n.byte 2b-1b,5b-4b\n.popsection\n"
#else
#define CALLER_TEMPLATE(leaf,replacement) \
 "1: .skip 10,0x90\n2: call " leaf "\n" \
 ".pushsection .altinstr_replacement,\"ax\"\n" \
 "4: movabsq $0x100000000,%%rax\n5:\n.popsection\n" \
 ".pushsection .altinstructions,\"a\"\n" \
 ".long 1b-.,4b-.,297\n.byte 2b-1b,5b-4b\n.popsection\n"
#endif
#ifdef NATIVE_INTEGER_DEFINITIONS
#define INTEGER_DEFINITIONS(value) do { \
 (value)=~(value); \
 asm volatile("" : "+a"(value)); \
 (value)=0U-(value); \
 asm volatile("" : "+a"(value)); \
 asm volatile("bswapl %0; imull %0,%0; incl %0; decl %0; " \
              "stc; adcl $-1,%0; stc; sbbl $-1,%0" : "+a"(value) : : "cc"); \
} while (0)
#else
#define INTEGER_DEFINITIONS(value) do {} while (0)
#endif
/* Default: the span ends before the CALL. The inline-alternative control
 * instead replaces the CALL with the leaf's identical arithmetic. */
SEC("syscall") __attribute__((noinline)) int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511;
 unsigned value=seed==0?0:seed==1?~0U:seed<34?1U<<(seed-2):seed*0x9e3779b9U;
 unsigned long result;
 if (request->function) {
  INTEGER_DEFINITIONS(value);
  asm volatile(CALLER_TEMPLATE("caller_leaf2","rorq $17,%%rax; xorq $-23,%%rax"):"=a"(result):"a"(value):"memory","cc");
 } else {
  INTEGER_DEFINITIONS(value);
  asm volatile(CALLER_TEMPLATE("caller_leaf1","addq $17,%%rax"):"=a"(result):"a"(value):"memory","cc");
 }
 closure_answer.values[0]=result;
 closure_answer.values[1]=value;
 closure_answer.values[2]=seed;
 closure_answer.values[3]=request->function;
 closure_answer.result=0;closure_answer.untouched=0;
 return 0;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
int main(void) {
 for(unsigned function=0;function<2;++function)for(unsigned seed=0;seed<512;++seed) {
  struct request request={function,seed};write_closure_driver(&request);
  printf("CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,
   closure_answer.result,closure_answer.untouched,closure_answer.values[0],
   closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
 }
 return 0;
}
#endif
