/* SPDX-License-Identifier: GPL-2.0-only */
/* One MOV-to-control-register family; write the unchanged running value. */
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
SEC("syscall") int write_closure_driver(const struct request *request)
{
 unsigned seed=request->seed&511;
 unsigned long a=(seed*0x9e3779b97f4a7c15UL)^0x123456789abcdef0UL;
 unsigned long b=seed&1?a:a^0x8000000000000000UL;
 unsigned long before,after;
 unsigned char carry,zero,sign,overflow,parity;
#define WRITE_ASM(number, prefix) \
 asm volatile("cmpq %[b],%[a];stc;" prefix "movq %[value],%%cr" #number \
 : "=@ccc"(carry),"=@ccz"(zero),"=@ccs"(sign),"=@cco"(overflow),"=@ccp"(parity) \
 : [value] "r"(before),[a] "r"(a),[b] "r"(b) : "memory")
#define WRITE(number) do { \
 asm volatile("mov %%cr" #number ",%0":"=r"(before)); \
 if(seed&2) { WRITE_ASM(number, ""); } \
 else { WRITE_ASM(number, ".byte 0x66;"); } \
 asm volatile("mov %%cr" #number ",%0":"=r"(after)); \
 } while(0)
 if(request->function&1) { WRITE(4); } else { WRITE(0); }
#undef WRITE
#undef WRITE_ASM
 closure_answer.result=carry|(zero<<1)|(sign<<2)|(overflow<<3)|(parity<<4);
 closure_answer.untouched=before!=after || carry!=1 || zero!=(a==b);
 closure_answer.values[0]=before;closure_answer.values[1]=after;
 closure_answer.values[2]=a;closure_answer.values[3]=b;
 return 0;
}
#ifndef NATIVE_KERNEL_BUILTIN
char closure_license[] SEC("license")="GPL";
#else
static bool native_enabled;
static int __init enable_native(char *unused) {native_enabled=true;return 1;}
__setup("p_control_writes_native",enable_native);
static int __init control_writes_oracle(void)
{
 if(!native_enabled)return 0;
 for(unsigned function=0;function<2;++function)for(unsigned seed=0;seed<512;++seed) {
  struct request request={function,seed};write_closure_driver(&request);
  pr_err("CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,
   closure_answer.result,closure_answer.untouched,closure_answer.values[0],
   closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
 }
 pr_err("CONTROL_WRITES_NATIVE_DONE\n");return 0;
}
late_initcall(control_writes_oracle);
#endif
