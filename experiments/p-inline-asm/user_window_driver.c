/* SPDX-License-Identifier: GPL-2.0-only */
/* Balanced user-access windows; native Linux and eBPF run separately. */
#ifdef NATIVE_KERNEL_BUILTIN
#include <linux/init.h>
#include <linux/printk.h>
#include <asm/cpufeature.h>
#define SEC(name)
#else
#define SEC(name) __attribute__((section(name),used))
#endif
struct request { unsigned function,seed; };
struct answer { int result; unsigned untouched; unsigned long values[4]; };
volatile struct answer closure_answer SEC(".bss.answer");
volatile unsigned long user_window_words[4] SEC(".bss.window_words");

#define READ_FLAGS(value) asm volatile("pushfq; popq %0" : "=r"(value) : : "memory")
#define AC_BIT (1UL << 18)
#ifdef FILE_USER_WINDOW_DRIVER
/* Real file-assembly C ABI; both branches discharge their access window. */
extern unsigned long file_user_window(unsigned long value,unsigned long choose);
#endif

SEC("syscall") int write_closure_driver(const struct request *request)
{
 unsigned seed=request->seed&511;
 unsigned long a=(seed*0x9e3779b97f4a7c15UL)^0x89abcdef01234567UL;
 unsigned long b=(seed*0xd6e8feb86659fd93UL)^0xfedcba9876543210UL;
 unsigned long c=~a,d=~b,before,opened,closed;
#ifdef FILE_USER_WINDOW_DRIVER
 unsigned long choose=request->function&1UL,file_result;
#endif
 user_window_words[0]=a; user_window_words[1]=b;
 user_window_words[2]=c; user_window_words[3]=d;
 /* Select incoming arithmetic flags before the single source basic block.
  * Initial physical flags can differ between the two guests; compare only
  * the instruction's changes, retaining every non-AC bit in the XORs. */
 if (request->function) asm volatile("stc" : : : "memory");
 else asm volatile("clc" : : : "memory");
 READ_FLAGS(before);
 asm volatile("stac" : : : "memory");
 READ_FLAGS(opened);
#ifdef FILE_USER_WINDOW_DRIVER
 /* Carry the same owed cleanup through a bounded loop and two exits. */
 for (unsigned remaining=(seed&7)+1;remaining;--remaining)
  asm volatile("" : : : "memory");
 if (choose) {
  asm volatile("stc" : : : "memory");
  asm volatile("clac" : : : "memory");
 } else {
  asm volatile("clc" : : : "memory");
  asm volatile("clac" : : : "memory");
 }
#else
 asm volatile("clac" : : : "memory");
#endif
#ifdef FILE_USER_WINDOW_DRIVER
 file_result=file_user_window(a,choose);
#endif
 READ_FLAGS(closed);
 /* CLAC has already run before all reporting and validation. */
 closure_answer.result=0;
#ifdef FILE_USER_WINDOW_DRIVER
 closure_answer.result=file_result!=((a^(choose?0x54321UL:0x12345UL))+(choose?11UL:7UL));
#endif
 closure_answer.untouched=user_window_words[0]!=a || user_window_words[1]!=b ||
  user_window_words[2]!=c || user_window_words[3]!=d;
 /* Keep raw snapshots: calculating masks here can move arithmetic between
  * CLAC and PUSHF after BPF lowering. The family runner compares changes. */
 closure_answer.values[0]=before;
 closure_answer.values[1]=opened;
 closure_answer.values[2]=closed;
 closure_answer.values[3]=user_window_words[0]^(user_window_words[1]*3UL)^
  (user_window_words[2]*5UL)^(user_window_words[3]*7UL);
#ifdef FILE_USER_WINDOW_DRIVER
 /* The helper clobbers arithmetic flags by its ordinary C ABI. The variant
  * compares AC transitions and this scalar/data digest, not non-AC XORs.
  */
 closure_answer.values[3]^=file_result;
#endif
 return 0;
}
#ifndef NATIVE_KERNEL_BUILTIN
char closure_license[] SEC("license")="GPL";
#else
static bool user_window_native_enabled;
static int __init enable_user_window_native(char *unused)
{
 user_window_native_enabled=true; return 1;
}
__setup("p_user_window_native",enable_user_window_native);
static int __init user_window_native_init(void)
{
 if (!user_window_native_enabled) return 0;
 if (!boot_cpu_has(X86_FEATURE_SMAP)) {
  pr_err("USER_WINDOW_NATIVE_UNSUPPORTED SMAP\n"); return 0;
 }
 for (unsigned function=0;function<2;++function)
  for (unsigned seed=0;seed<512;++seed) {
   struct request request={function,seed};
   write_closure_driver(&request);
   pr_err("CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,
    closure_answer.result,closure_answer.untouched,closure_answer.values[0],
    closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
  }
 pr_err("USER_WINDOW_NATIVE_DONE\n"); return 0;
}
late_initcall(user_window_native_init);
#endif
