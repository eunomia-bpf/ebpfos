/* SPDX-License-Identifier: GPL-2.0-only */
/* The original Linux safe-RDMSR handler, including flags and full registers. */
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
SEC("syscall") int write_closure_driver(const struct request *request)
{
 unsigned seed=request->seed&511;
 // PAT, SYSENTER_CS, EFER are stable across separate boots on this CPU.
 unsigned index=(seed&3)==0?0x277:(seed&3)==1?0x174:(seed&3)==2?0xc0000080:0xdeadbeef;
 unsigned long low,high,error;
 unsigned char carry,zero;
 if (request->function&1) {
  asm volatile("cmpl $0,%6;stc\n1: rdmsr\nxor %0,%0\n2:\n"
      _ASM_EXTABLE_TYPE_REG(1b,2b,EX_TYPE_RDMSR_SAFE,%0)
      : "=r"(error),"=a"(low),"=d"(high),"=@ccc"(carry),"=@ccz"(zero) : "c"(index),"r"(seed&1));
 } else {
  // No success XOR: observe RDMSR and handler flag preservation, including
  // an arbitrary error-register value on successful reads.
  error=0xa5a5ffff00000000UL^seed;
  asm volatile("cmpl $0,%6;stc\n1: rdmsr\n2:\n"
      _ASM_EXTABLE_TYPE_REG(1b,2b,EX_TYPE_RDMSR_SAFE,%0)
      : "+r"(error),"=a"(low),"=d"(high),"=@ccc"(carry),"=@ccz"(zero)
      : "c"(index),"r"(seed&1));
 }
 closure_answer.result=carry;closure_answer.untouched=zero;
 closure_answer.values[0]=low;closure_answer.values[1]=high;
 closure_answer.values[2]=error;closure_answer.values[3]=index;
 return 0;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
static bool native_enabled;
static int __init enable_native(char *unused) { native_enabled=true; return 1; }
__setup("rdmsr_native",enable_native);
static int __init rdmsr_oracle(void)
{
 if (!native_enabled) return 0;
 for (unsigned function=0;function<2;function++) for (unsigned seed=0;seed<512;seed++) {
  struct request request={function,seed};write_closure_driver(&request);
  pr_info("RDMSR_CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,
   closure_answer.result,closure_answer.untouched,closure_answer.values[0],
   closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
 }
 return 0;
}
late_initcall(rdmsr_oracle);
#endif
