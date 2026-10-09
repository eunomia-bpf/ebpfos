/* SPDX-License-Identifier: GPL-2.0-only */
/* One safe WRMSR, its original fixup, register preservation and flags. */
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
static unsigned long read_aux(void)
{
 unsigned long low,high;
 int error;
 asm volatile("1: rdmsr\nxor %0,%0\n2:\n"
     _ASM_EXTABLE_TYPE_REG(1b,2b,EX_TYPE_RDMSR_SAFE,%0)
     : "=r"(error),"=a"(low),"=d"(high) : "c"(0xc0000103U));
 return low | (high << 32);
}
static void restore_aux(unsigned long saved)
{
 int error;
 asm volatile("1: wrmsr\nxor %0,%0\n2:\n"
     _ASM_EXTABLE_TYPE_REG(1b,2b,EX_TYPE_WRMSR_SAFE,%0)
     : "=r"(error) : "c"(0xc0000103U),"a"((unsigned)saved),"d"((unsigned)(saved>>32)));
}
SEC("syscall") int write_closure_driver(const struct request *request)
{
 unsigned seed=request->seed&511;
 unsigned index=(seed&1)?0xdeadbeefU:0xc0000103U;
 unsigned long saved=read_aux();
 unsigned long low=0xa53c000000000000UL|((seed*0x9e3779b9U)^0x12345678U);
 unsigned long high=0xdead000000000000UL;
 unsigned long error=0xa5a5ffff00000000UL^seed;
 unsigned char carry,zero;
 if (request->function&1) {
  asm volatile("cmpl $0,%6;stc\n1: wrmsr\nxor %0,%0\n2:\n"
      _ASM_EXTABLE_TYPE_REG(1b,2b,EX_TYPE_WRMSR_SAFE,%0)
      : "+r"(error),"+a"(low),"+d"(high),"=@ccc"(carry),"=@ccz"(zero)
      : "c"(index),"r"(seed&1));
 } else {
  asm volatile("cmpl $0,%6;stc\n1: wrmsr\n2:\n"
      _ASM_EXTABLE_TYPE_REG(1b,2b,EX_TYPE_WRMSR_SAFE,%0)
      : "+r"(error),"+a"(low),"+d"(high),"=@ccc"(carry),"=@ccz"(zero)
      : "c"(index),"r"(seed&1));
 }
 unsigned long observed=read_aux();
 restore_aux(saved);
 unsigned bad=low!=(0xa53c000000000000UL|((seed*0x9e3779b9U)^0x12345678U)) || high!=0xdead000000000000UL;
 if (!(seed&1)) bad|=observed!=(unsigned)low;
 else bad|=observed!=saved;
 closure_answer.result=carry;closure_answer.untouched=zero|(bad<<1);
 closure_answer.values[0]=low;closure_answer.values[1]=high;
 closure_answer.values[2]=error;closure_answer.values[3]=index;
 return 0;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
static bool native_enabled;
static int __init enable_native(char *unused) { native_enabled=true; return 1; }
__setup("wrmsr_native",enable_native);
static int __init wrmsr_oracle(void)
{
 if (!native_enabled) return 0;
 for (unsigned function=0;function<2;function++) for (unsigned seed=0;seed<512;seed++) {
  struct request request={function,seed};write_closure_driver(&request);
  pr_info("WRMSR_CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,
   closure_answer.result,closure_answer.untouched,closure_answer.values[0],
   closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
 }
 return 0;
}
late_initcall(wrmsr_oracle);
#endif
