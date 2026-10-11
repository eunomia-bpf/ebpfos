/* SPDX-License-Identifier: GPL-2.0-only */
/* One cache-control family; native Linux and compiled eBPF run separately. */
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
struct answer closure_answer SEC(".bss.answer");
unsigned long cache_control_words[4] SEC(".bss.cache_words");

#define CACHE_ASM(instruction) \
 asm volatile("cmpq %5,%6; " instruction \
  : "=@ccc"(carry),"=@ccz"(zero),"=@ccs"(sign),"=@cco"(overflow),"=@ccp"(parity) \
  : "r"(a),"r"(b) : "memory")
SEC("syscall") int write_closure_driver(const struct request *request)
{
 unsigned seed=request->seed&511;
 unsigned long a=seed==0?0:seed==1?~0UL:
  (seed*0x9e3779b97f4a7c15UL)^0x89abcdef01234567UL;
 unsigned long b=seed<2?0:seed==2?a:seed==3?1UL<<63:
  (seed*0xd6e8feb86659fd93UL)^0xfedcba9876543210UL;
 unsigned long result=b-a;
 unsigned char carry,zero,sign,overflow,parity;
 cache_control_words[0]=a; cache_control_words[1]=b;
 cache_control_words[2]=result; cache_control_words[3]=0x123456789abcdef0UL;
 if (request->function) { CACHE_ASM("wbnoinvd"); }
 else { CACHE_ASM("wbinvd"); }
 unsigned flags=carry|(zero<<1)|(sign<<2)|(overflow<<3)|(parity<<4);
 unsigned byte=result&255;
 byte^=byte>>4; byte^=byte>>2; byte^=byte>>1;
 unsigned expected=(b<a)|((result==0)<<1)|((result>>63)<<2)|
  (((((b^a)&(b^result))>>63)&1)<<3)|((!(byte&1))<<4);
 closure_answer.result=0;
 closure_answer.untouched=flags!=expected || cache_control_words[0]!=a ||
  cache_control_words[1]!=b || cache_control_words[2]!=result ||
  cache_control_words[3]!=0x123456789abcdef0UL;
 closure_answer.values[0]=cache_control_words[0];
 closure_answer.values[1]=cache_control_words[1];
 closure_answer.values[2]=cache_control_words[2];
 closure_answer.values[3]=flags;
 return 0;
}
#ifndef NATIVE_KERNEL_BUILTIN
char closure_license[] SEC("license")="GPL";
#else
static bool cache_native_enabled;
static int __init enable_cache_native(char *unused)
{
 cache_native_enabled=true; return 1;
}
__setup("p_cache_native",enable_cache_native);
static int __init cache_native_init(void)
{
 if (!cache_native_enabled) return 0;
 if (!boot_cpu_has(X86_FEATURE_WBNOINVD)) {
  pr_err("CACHE_NATIVE_UNSUPPORTED WBNOINVD\n"); return 0;
 }
 for (unsigned function=0;function<2;++function)
  for (unsigned seed=0;seed<512;++seed) {
   struct request request={function,seed};
   write_closure_driver(&request);
   pr_err("CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,
    closure_answer.result,closure_answer.untouched,closure_answer.values[0],
    closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
  }
 pr_err("CACHE_NATIVE_DONE\n"); return 0;
}
late_initcall(cache_native_init);
#endif
