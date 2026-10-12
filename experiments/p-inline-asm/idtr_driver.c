/* SPDX-License-Identifier: GPL-2.0-only */
/* One IDTR-transfer family; load only the descriptor just read on this CPU. */
#ifdef NATIVE_KERNEL_BUILTIN
#include <linux/init.h>
#include <linux/printk.h>
#include <linux/sched.h>
#define SEC(name)
#else
#define SEC(name) __attribute__((section(name),used))
#endif
struct table_descriptor { unsigned short limit; unsigned long base; } __attribute__((packed));
struct guarded_descriptor {
 unsigned char head[3]; struct table_descriptor table; unsigned char tail[3];
} __attribute__((packed));
_Static_assert(sizeof(struct table_descriptor)==10,"64-bit descriptor operand");
struct request { unsigned function,seed; };
struct answer { int result; unsigned untouched; unsigned long values[4]; };
struct answer closure_answer SEC(".bss.answer");
#if defined(GDTR_READ) || defined(GDTR_LOAD)
#define READ_TABLE "sgdt "
#else
#define READ_TABLE "sidt "
#endif
#ifdef GDTR_LOAD
#define LOAD_TABLE "lgdt "
#else
#define LOAD_TABLE "lidt "
#endif
static struct guarded_descriptor first SEC(".bss.first"),second SEC(".bss.second");
#ifdef IDTR_SHORT
static unsigned char short_operand[9] SEC(".bss.short");
#endif
SEC("syscall") int write_closure_driver(const struct request *request)
{
#if defined(IDTR_SHORT)
#ifdef GDTR_LOAD
 asm volatile(LOAD_TABLE "%0"::"m"(*(struct table_descriptor *)short_operand):"memory");
#else
 asm volatile(READ_TABLE "%0":"=m"(*(struct table_descriptor *)short_operand));
#endif
 return 0;
#elif defined(IDTR_NULL)
#ifdef GDTR_LOAD
 asm volatile(LOAD_TABLE "%0"::"m"(*(struct table_descriptor *)0):"memory");
#else
 asm volatile(READ_TABLE "%0":"=m"(*(struct table_descriptor *)0));
#endif
 return 0;
#elif defined(IDTR_UNINITIALIZED)
 struct table_descriptor uninitialized;
 asm volatile(LOAD_TABLE "%0"::"m"(uninitialized));
 return 0;
#elif defined(IDTR_PARTIAL)
 struct table_descriptor partial;
 partial.limit=4095;
 asm volatile(LOAD_TABLE "%0"::"m"(partial));
 return 0;
#else
 unsigned seed=request->seed&511;unsigned long a=seed*0x9e3779b97f4a7c15UL;
 unsigned long b=seed&1?a:a^0x8000000000000000UL;
 volatile unsigned char *one=(volatile unsigned char *)&first,*two=(volatile unsigned char *)&second;
 for(unsigned i=0;i<16;++i) {one[i]=(seed+i*17)&255;two[i]=(seed+i*31)&255;}
 if(seed&4) asm volatile(".byte 0x66;" READ_TABLE "%0":"=m"(first.table));
 else asm volatile(READ_TABLE "%0":"=m"(first.table));
#ifndef GDTR_READ
 if(seed&8) {
  struct table_descriptor local={0};
  asm volatile(READ_TABLE "%0":"=m"(local));
  asm volatile(LOAD_TABLE "%0"::"m"(local):"memory");
 }
#endif
 unsigned char carry,zero,sign,overflow,parity;
#define FLAGS "=@ccc"(carry),"=@ccz"(zero),"=@ccs"(sign),"=@cco"(overflow),"=@ccp"(parity)
 if(request->function&1) {
#ifdef GDTR_READ
  if(seed&2) asm volatile("cmpq %[b],%[a];stc;sgdt %[table]":FLAGS,[table]"=m"(second.table)
    :[a]"r"(a),[b]"r"(b):"memory");
  else asm volatile("cmpq %[b],%[a];stc;.byte 0x66;sgdt %[table]":FLAGS,[table]"=m"(second.table)
    :[a]"r"(a),[b]"r"(b):"memory");
#else
  if(seed&2) asm volatile("cmpq %[b],%[a];stc;" LOAD_TABLE "%[table]":FLAGS
    :[a]"r"(a),[b]"r"(b),[table]"m"(first.table):"memory");
  else asm volatile("cmpq %[b],%[a];stc;.byte 0x66;" LOAD_TABLE "%[table]":FLAGS
    :[a]"r"(a),[b]"r"(b),[table]"m"(first.table):"memory");
#endif
 } else asm volatile("cmpq %[b],%[a];stc":FLAGS:[a]"r"(a),[b]"r"(b));
#undef FLAGS
 asm volatile(READ_TABLE "%0":"=m"(second.table));
 unsigned bad=carry!=1 || zero!=(a==b),changed=0;
 for(unsigned i=0;i<16;++i) {
  if(i<3 || i>=13)bad|=one[i]!=((seed+i*17)&255) || two[i]!=((seed+i*31)&255);
  else changed|=one[i]^two[i];
 }
 closure_answer.result=carry|(zero<<1)|(sign<<2)|(overflow<<3)|(parity<<4);
 closure_answer.untouched=bad|changed;
 closure_answer.values[0]=changed;closure_answer.values[1]=first.table.limit;
 closure_answer.values[2]=a;closure_answer.values[3]=b;
 return 0;
#endif
}
#ifndef NATIVE_KERNEL_BUILTIN
char closure_license[] SEC("license")="GPL";
#else
static bool native_enabled;
static int __init enable_native(char *unused) {native_enabled=true;return 1;}
__setup("p_idtr_native",enable_native);
static int __init idtr_oracle(void)
{
 if(!native_enabled)return 0;
 migrate_disable();
 for(unsigned function=0;function<2;++function)for(unsigned seed=0;seed<512;++seed) {
  struct request request={function,seed};write_closure_driver(&request);
  pr_err("CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,
   closure_answer.result,closure_answer.untouched,closure_answer.values[0],
   closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
 }
 migrate_enable();
 pr_err("IDTR_NATIVE_DONE\n");return 0;
}
late_initcall(idtr_oracle);
#endif
