/* SPDX-License-Identifier: GPL-2.0-only */
/* One protected direct-CALL family with real file-assembly register ABIs.
 * Calls do not fault in this differential; recovery admission is checked by
 * the separate load-only controls, without faulting a native kernel stack.
 */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request { unsigned function,seed; };
struct answer { int result; unsigned untouched; unsigned long values[4]; };
struct answer closure_answer SEC(".bss.answer");
static unsigned char destination_bytes[32] SEC(".bss.call_destination");
static unsigned char source_bytes[32] SEC(".bss.call_source");

/* The same explicit stack output used by Linux ASM_CALL_CONSTRAINT. Keep
 * its read_register/write_register round trip in the source IR; only the
 * count result and stack output are observed after the assembly CALL.
 */
register unsigned long protected_call_stack __asm__("rsp");
#define CALL_STACK_CONSTRAINT "+r"(protected_call_stack)
#define CALL_EXCEPTION \
 ".pushsection __ex_table,\"a\"\n" \
 ".balign 4\n" \
 ".long 1b - .\n" \
 ".long 2b - .\n" \
 ".long 3\n" \
 ".popsection\n"

/* No C declarations for the leaves: MC discovers their RCX/RDI/RSI/RSP
 * register ABI from these real source calls, as for assembly-only callees.
 */
SEC("syscall") int write_closure_driver(const struct request *request)
{
 unsigned seed=request->seed&511;
 unsigned function=request->function&1;
 unsigned long value=seed==0?0:seed==1?~0UL:seed<66?1UL<<(seed-2):
     (seed*0x9e3779b97f4a7c15UL)^0xdeadbeef071a3579UL;
 unsigned long remaining=value;
 void *destination=destination_bytes+(seed&15);
 const void *source=source_bytes+((seed>>4)&15);
 if (function) {
  asm volatile("1: call protected_call_leaf1\n2:\n" CALL_EXCEPTION
               : "+c"(remaining), "+D"(destination), "+S"(source),
                 CALL_STACK_CONSTRAINT
               : : "rax","rdx","r8","r9","r10","r11","memory","cc");
 } else {
  asm volatile("1: call protected_call_leaf0\n2:\n" CALL_EXCEPTION
               : "+c"(remaining), "+D"(destination), "+S"(source),
                 CALL_STACK_CONSTRAINT
               : : "rax","rdx","r8","r9","r10","r11","memory","cc");
 }
 // A second protected CALL needs the DF fact from both first-call outcomes.
 destination=destination_bytes+(seed&15);
 source=source_bytes+((seed>>4)&15);
 asm volatile("1: call protected_call_leaf0\n2:\n" CALL_EXCEPTION
              : "+c"(remaining), "+D"(destination), "+S"(source),
                CALL_STACK_CONSTRAINT
              : : "rax","rdx","r8","r9","r10","r11","memory","cc");
 closure_answer.result=0;
 closure_answer.untouched=0;
 closure_answer.values[0]=remaining;
 closure_answer.values[1]=value;
 closure_answer.values[2]=function?((value^0x12345UL)+7UL):(value+14UL);
 closure_answer.values[3]=0;
 return 0;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
int main(void)
{
 for (unsigned function=0;function<2;function++) for (unsigned seed=0;seed<512;seed++) {
  struct request request={function,seed}; write_closure_driver(&request);
  printf("CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,
   closure_answer.result,closure_answer.untouched,closure_answer.values[0],
   closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
 }
 return 0;
}
#endif
