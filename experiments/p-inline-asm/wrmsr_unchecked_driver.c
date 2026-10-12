/* SPDX-License-Identifier: GPL-2.0-only */
/* Linux EX_TYPE_WRMSR: preserves full AX/DX, retains the source error sentinel. */
#ifdef NATIVE_KERNEL_BUILTIN
#include <linux/init.h>
#include <linux/printk.h>
#include <linux/sched.h>
#include <asm/asm.h>
#define SEC(name)
#else
#define SEC(name) __attribute__((section(name),used))
#define _ASM_EXTABLE_TYPE(from,to,type) ".pushsection __ex_table,\"a\"\n.balign 4\n.long " #from "-.\n.long " #to "-.\n.long " #type "\n.popsection\n"
#endif
struct request { unsigned function,seed; };
struct answer { int result; unsigned untouched; unsigned long values[4]; };
struct answer closure_answer SEC(".bss.answer");
#define UNCHECKED_WRITE(site) \
 asm volatile("# type8-site-" site "\ncmpl $0,%6;stc\n1: wrmsr\n2:\n" \
  _ASM_EXTABLE_TYPE(1b,2b,8) \
  : "+a"(low),"+d"(high),"+r"(error),"=@ccc"(carry),"=@ccz"(zero) \
  : "c"(index),"r"(seed&1))
SEC("syscall") int write_closure_driver(const struct request *request)
{
 unsigned seed=request->seed&511;
 /* EFER success controls write its unchanged full value; no scratch mutation. */
 unsigned current_low,current_high;
 int read_error;
 asm volatile("1: rdmsr; xorl %0,%0;2:\n" _ASM_EXTABLE_TYPE(1b,2b,1547)
  : "=S"(read_error),"=a"(current_low),"=d"(current_high) : "c"(0xc0000080U));
 if(read_error) { closure_answer.untouched=1; return read_error; }
 unsigned index=seed&1?0xdeadbeefU:0xc0000080U;
 unsigned low_word=seed&1?0xfeed0000U|seed:current_low;
 unsigned high_word=seed&1?0xabc00000U|seed:current_high;
 unsigned long low=(0xa53c000000000000UL|((unsigned long)seed<<32))|low_word;
 unsigned long high=(0xdead000000000000UL|((unsigned long)seed<<32))|high_word;
 unsigned long original_low=low,original_high=high;
 unsigned long error=0xa5a5ffff00000000UL^seed;
 unsigned char carry,zero;
 /* Two distinct original fault sites share the original Linux warning state. */
 if(request->function) { UNCHECKED_WRITE("A"); }
 else { UNCHECKED_WRITE("B"); }
 unsigned observed_low,observed_high;
 int observed_error;
 asm volatile("1: rdmsr; xorl %0,%0;2:\n" _ASM_EXTABLE_TYPE(1b,2b,1547)
  : "=S"(observed_error),"=a"(observed_low),"=d"(observed_high) : "c"(0xc0000080U));
 unsigned bad=observed_error || low!=original_low || high!=original_high ||
  error!=(0xa5a5ffff00000000UL^seed) || carry!=1 || zero!=!(seed&1) ||
  observed_low!=current_low || observed_high!=current_high;
 closure_answer.result=carry;closure_answer.untouched=bad;
 closure_answer.values[0]=low;closure_answer.values[1]=high;
 closure_answer.values[2]=error;closure_answer.values[3]=index;
 return 0;
}
#ifndef NATIVE_KERNEL_BUILTIN
char closure_license[] SEC("license")="GPL";
#else
static bool native_enabled;
static int __init enable_native(char *unused) {native_enabled=true;return 1;}
__setup("p_wrmsr_unchecked_native",enable_native);
static int __init wrmsr_unchecked_oracle(void)
{
 if(!native_enabled)return 0;
 for(unsigned function=0;function<2;++function)for(unsigned seed=0;seed<512;++seed) {
  struct request request={function,seed};
  migrate_disable();write_closure_driver(&request);migrate_enable();
  pr_err("CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,
   closure_answer.result,closure_answer.untouched,closure_answer.values[0],
   closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
 }
 pr_err("WRMSR_UNCHECKED_NATIVE_DONE\n");return 0;
}
late_initcall(wrmsr_unchecked_oracle);
#endif
