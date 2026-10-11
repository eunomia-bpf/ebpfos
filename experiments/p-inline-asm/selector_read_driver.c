/* SPDX-License-Identifier: GPL-2.0-only */
/* Visible selector reads, full destination values and preserved flags. */
#ifdef NATIVE_KERNEL_BUILTIN
#include <linux/init.h>
#include <linux/printk.h>
#define SEC(name)
#else
#define SEC(name) __attribute__((section(name),used))
#endif
struct request { unsigned function,seed; };
struct answer { int result; unsigned untouched; unsigned long values[4]; };
struct answer closure_answer SEC(".bss.answer");
#define SELECTOR_ASM(s0,s1,s2) \
 asm volatile("cmpq %8,%9; movl %%" s0 ",%k0; movl %%" s1 ",%k1; movl %%" s2 ",%k2" \
  : "+r"(v0),"+r"(v1),"+d"(v2),"=@ccc"(carry),"=@ccz"(zero), \
    "=@ccs"(sign),"=@cco"(overflow),"=@ccp"(parity) : "r"(a),"r"(b))
SEC("syscall") int write_closure_driver(const struct request *request)
{
 unsigned seed=request->seed&511;
 unsigned long a=seed==0?0:seed==1?~0UL:
  (seed*0x9e3779b97f4a7c15UL)^0x89abcdef01234567UL;
 unsigned long b=seed<2?0:seed==2?a:seed==3?1UL<<63:
  (seed*0xd6e8feb86659fd93UL)^0xfedcba9876543210UL;
 unsigned long v0=~a,v1=~b,v2=0xfedcba9876543210UL^a;
 unsigned char carry,zero,sign,overflow,parity;
 if (request->function) { SELECTOR_ASM("es","fs","gs"); }
 else { SELECTOR_ASM("cs","ss","ds"); }
 unsigned flags=carry|(zero<<1)|(sign<<2)|(overflow<<3)|(parity<<4);
 unsigned long result=b-a;
 unsigned byte=result&255;
 byte^=byte>>4; byte^=byte>>2; byte^=byte>>1;
 unsigned expected=(b<a)|((result==0)<<1)|((result>>63)<<2)|
  (((((b^a)&(b^result))>>63)&1)<<3)|((!(byte&1))<<4);
 closure_answer.result=0;
 closure_answer.untouched=flags!=expected || (v0>>16) || (v1>>16) || (v2>>16);
 closure_answer.values[0]=v0;
 closure_answer.values[1]=v1;
 closure_answer.values[2]=v2;
 closure_answer.values[3]=flags;
 return 0;
}
#ifndef NATIVE_KERNEL_BUILTIN
char closure_license[] SEC("license")="GPL";
#else
static bool selector_native_enabled;
static int __init enable_selector_native(char *unused)
{
 selector_native_enabled=true; return 1;
}
__setup("p_selector_native",enable_selector_native);
static int __init selector_native_init(void)
{
 if (!selector_native_enabled) return 0;
 for (unsigned function=0;function<2;++function)
  for (unsigned seed=0;seed<512;++seed) {
   struct request request={function,seed};
   write_closure_driver(&request);
   pr_err("CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,
    closure_answer.result,closure_answer.untouched,closure_answer.values[0],
    closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
  }
 pr_err("SELECTOR_NATIVE_DONE\n"); return 0;
}
late_initcall(selector_native_init);
#endif
