/* SPDX-License-Identifier: GPL-2.0-only */
/* One REP MOVSB family: file assembly (MCE fixup) and inline assembly (UA). */
#include <linux/types.h>
#include <asm/asm.h>
#ifdef NATIVE_ORACLE
#include <linux/init.h>
#include <linux/printk.h>
#define SEC(name)
#else
#define SEC(name) __attribute__((section(name),used))
#endif
struct request { unsigned function,seed; };
struct answer { int result; unsigned untouched; unsigned long values[4]; };
struct answer closure_answer SEC(".bss.answer");
static unsigned char bytes[64] SEC(".bss.bytes");

SEC("syscall") int write_closure_driver(const struct request *request)
{
 unsigned seed=request->seed&511;
 unsigned long count=seed&31, remaining=count, hash=0, sum=0;
 unsigned char carry=0;
 void *destination=bytes+8+((seed>>4)%9);
 const void *source=bytes+4+((seed>>3)%9);
 for (unsigned i=0;i<64;i++) bytes[i]=(seed*17+i*29)^0xa5;
 if (request->function) {
  asm volatile("stc\n1: rep movsb\n2:\n"
               _ASM_EXTABLE_TYPE(1b, 2b, EX_TYPE_UACCESS)
               : "+c"(remaining), "+D"(destination), "+S"(source), "=@ccc"(carry)
               : : "memory");
 } else {
  /* Bind the complete incoming RDX explicitly. Linux's i32 C declaration
   * alone does not bind its high bits, which this .S body reads with MOVQ. */
  asm volatile("call copy_mc_enhanced_fast_string"
               : "=a"(remaining), "+D"(destination), "+S"(source), "+d"(count)
               : : "rcx", "r8", "r9", "r10", "r11", "memory", "cc");
 }
 for (unsigned i=0;i<64;i++) {
  hash=(hash<<5)^bytes[i]^(hash>>59);
  sum+=bytes[i]*(i+1);
 }
 closure_answer.result=remaining;
 closure_answer.untouched=0;
 closure_answer.values[0]=hash;
 closure_answer.values[1]=sum;
 closure_answer.values[2]=count;
 closure_answer.values[3]=carry;
 return 0;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
static int __init fault_rep_oracle(void)
{
 for (unsigned function=0;function<2;function++) for (unsigned seed=0;seed<512;seed++) {
  struct request request={function,seed};write_closure_driver(&request);
  pr_info("REP_CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,
   closure_answer.result,closure_answer.untouched,closure_answer.values[0],
   closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
 }
 return 0;
}
late_initcall(fault_rep_oracle);
#endif
