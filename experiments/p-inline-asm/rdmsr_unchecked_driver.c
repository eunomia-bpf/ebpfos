/* SPDX-License-Identifier: GPL-2.0-only */
/* Linux EX_TYPE_RDMSR: zeros full AX/DX, retains the source error sentinel. */
#ifdef NATIVE_KERNEL_BUILTIN
#include <linux/init.h>
#include <linux/printk.h>
#include <asm/asm.h>
#define SEC(name)
#else
#define SEC(name) __attribute__((section(name),used))
#define _ASM_EXTABLE_TYPE(from,to,type) ".pushsection __ex_table,\"a\"\n.balign 4\n.long " #from "-.\n.long " #to "-.\n.long " #type "\n.popsection\n"
#endif
struct request { unsigned function,seed; };
struct answer { int result; unsigned untouched; unsigned long values[4]; };
struct answer closure_answer SEC(".bss.answer");
#define UNCHECKED_READ(site) \
 asm volatile("# type9-site-" site "\ncmpl $0,%6;stc\n1: rdmsr\n2:\n" \
  _ASM_EXTABLE_TYPE(1b,2b,9) \
  : "+a"(low),"+d"(high),"+r"(error),"=@ccc"(carry),"=@ccz"(zero) \
  : "c"(index),"r"(seed&1))
SEC("syscall") int write_closure_driver(const struct request *request)
{
 unsigned seed=request->seed&511;
 unsigned index=(seed&3)==0?0x277U:(seed&3)==1?0x174U:(seed&3)==2?0xc0000080U:0xdeadbeefU;
 unsigned long low=0xa53c000000000000UL|seed,high=0xdead000000000000UL|seed;
 unsigned long error=0xa5a5ffff00000000UL^seed;
 unsigned char carry,zero;
 /* Two distinct original fault sites share the original Linux warning state. */
 if(request->function) { UNCHECKED_READ("A"); }
 else { UNCHECKED_READ("B"); }
 unsigned bad=error!=(0xa5a5ffff00000000UL^seed) || carry!=1 || zero!=!(seed&1) ||
  ((seed&3)==3 ? low!=0 || high!=0 : (low>>32)!=0 || (high>>32)!=0);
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
__setup("p_rdmsr_unchecked_native",enable_native);
static int __init rdmsr_unchecked_oracle(void)
{
 if(!native_enabled)return 0;
 for(unsigned function=0;function<2;++function)for(unsigned seed=0;seed<512;++seed) {
  struct request request={function,seed};write_closure_driver(&request);
  pr_err("CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,
   closure_answer.result,closure_answer.untouched,closure_answer.values[0],
   closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
 }
 pr_err("RDMSR_UNCHECKED_NATIVE_DONE\n");return 0;
}
late_initcall(rdmsr_unchecked_oracle);
#endif
