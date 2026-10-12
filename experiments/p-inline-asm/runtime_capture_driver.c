/* SPDX-License-Identifier: GPL-2.0-only */
/* Runtime-constant family: actual patching, then mutate only its source. */
#ifdef NATIVE_KERNEL_BUILTIN
#include <linux/init.h>
#include <linux/printk.h>
#include <asm/runtime-const.h>
#define SEC(name)
#define FAMILY_ENTRY __init
#else
#define SEC(name) __attribute__((section(name),used))
#define FAMILY_ENTRY
#define asm_inline asm
typedef int s32;
#include "../../kernel/arch/x86/include/asm/runtime-const.h"
#endif
unsigned long p_capture_pointer;
unsigned p_capture_shift;
unsigned p_capture_shift_zero;
struct request { unsigned function,seed; };
struct answer { int result; unsigned untouched; unsigned long values[4]; };
struct answer closure_answer SEC(".bss.answer");
__attribute__((__noinline__,section(".init.text"))) static void capture(void)
{
 runtime_const_init(ptr,p_capture_pointer);
 runtime_const_init(shift,p_capture_shift);
 runtime_const_init(shift,p_capture_shift_zero);
}
SEC("syscall") FAMILY_ENTRY int write_closure_driver(const struct request *request)
{
 unsigned seed=request->seed&511;
 unsigned long wanted=0xfedcba9876543210UL;
 unsigned shift=255;
 unsigned long input=(seed*0x9e3779b97f4a7c15UL)^0xa5a50000ffffffffUL;
 if(request->function) input=~input;
 p_capture_pointer=wanted;p_capture_shift=shift;p_capture_shift_zero=256;
 capture();
 /* These stores must never change a value captured in instruction text. */
 p_capture_pointer=seed;p_capture_shift=seed+17;p_capture_shift_zero=seed+33;
 unsigned long first=runtime_const_ptr(p_capture_pointer);
 unsigned long second=runtime_const_ptr(p_capture_pointer);
 unsigned narrow=runtime_const_shift_right_32((unsigned)input,p_capture_shift);
 unsigned long wide=runtime_const_shift_right_32(input,p_capture_shift);
 unsigned long unshifted=runtime_const_shift_right_32(input,p_capture_shift_zero);
 unsigned long mixed_pointer=~input,mixed_shift=input;
 unsigned char carry,shift_carry;
 asm volatile("stc;movq %2,%0\n1:\n.pushsection runtime_ptr_p_capture_pointer,\"a\"\n"
  ".long 1b-8-.\n.popsection" : "+r"(mixed_pointer),"=@ccc"(carry)
  : "i"(0x0123456789abcdefUL) : "cc");
#define MIXED_SHIFT(group) \
 asm volatile("testq %0,%0;stc;shrl $12,%k0\n1:\n.pushsection runtime_shift_" group ",\"a\"\n" \
  ".long 1b-1-.\n.popsection" : "+r"(mixed_shift),"=@ccc"(shift_carry) : : "cc")
 if(request->function) { MIXED_SHIFT("p_capture_shift_zero"); }
 else { MIXED_SHIFT("p_capture_shift"); }
#undef MIXED_SHIFT
 unsigned expected=(unsigned)input>>(shift&31);
 unsigned mixed_expected=(unsigned)input>>(request->function?0:31);
 unsigned expected_carry=request->function?1:((unsigned)input>>30)&1;
 closure_answer.result=carry|(shift_carry<<1);
 closure_answer.untouched=first!=wanted || second!=wanted || narrow!=expected || wide!=expected ||
   unshifted!=(unsigned)input || mixed_pointer!=wanted || carry!=1 ||
   mixed_shift!=mixed_expected || shift_carry!=expected_carry;
 closure_answer.values[0]=first;closure_answer.values[1]=mixed_pointer;
 closure_answer.values[2]=mixed_shift;closure_answer.values[3]=unshifted;
 return 0;
}
#ifndef NATIVE_KERNEL_BUILTIN
char closure_license[] SEC("license")="GPL";
#else
static bool native_enabled;
static int __init enable_native(char *unused) {native_enabled=true;return 1;}
__setup("p_runtime_capture_native",enable_native);
static int __init capture_oracle(void)
{
 if(!native_enabled)return 0;
 for(unsigned function=0;function<2;++function)for(unsigned seed=0;seed<512;++seed) {
  struct request request={function,seed};write_closure_driver(&request);
  pr_err("CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,
   closure_answer.result,closure_answer.untouched,closure_answer.values[0],
   closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
 }
 pr_err("RUNTIME_CAPTURE_NATIVE_DONE\n");return 0;
}
late_initcall(capture_oracle);
#endif
