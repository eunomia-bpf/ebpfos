/* SPDX-License-Identifier: GPL-2.0-only */
/* Compile with the configured kernel's flags and unmodified load macros. */
#include <linux/uaccess.h>
#include <asm/word-at-a-time.h>
#ifdef NATIVE_ORACLE
#include <linux/init.h>
#include <linux/printk.h>
#endif
#ifdef NATIVE_ORACLE
#define SEC(name)
#else
#define SEC(name) __attribute__((section(name),used))
#endif
struct request { unsigned function,seed; };
struct answer { int result; unsigned untouched; unsigned long values[4]; };
struct answer closure_answer SEC(".bss.answer");

SEC("syscall") int write_closure_driver(const struct request *request)
{
 unsigned seed=request->seed&511, width=8<<(seed&3), offset=(seed>>3)%9;
 unsigned char bytes[24] __attribute__((aligned(8)));
 unsigned long value=0, prefix=0;
 const void *source; int fault=0;
 for (unsigned i=0;i<24;i++) bytes[i]=(seed&31)?(seed*17+i*29)^0xa5:0;
 source=bytes+offset;
 if (request->function) {
  value=load_unaligned_zeropad(source);
 } else {
  __get_kernel_nofault(&prefix,bytes,u64,bad_prefix);
  if (width==8) __get_kernel_nofault(&value,source,u8,bad);
  else if (width==16) __get_kernel_nofault(&value,source,u16,bad);
  else if (width==32) __get_kernel_nofault(&value,source,u32,bad);
  else __get_kernel_nofault(&value,source,u64,bad);
 }
 goto done;
bad_prefix: prefix=0; fault=2; goto done;
bad: value=0; fault=1;
done:
 closure_answer.result=fault;
 closure_answer.untouched=0;
 closure_answer.values[0]=value;
 closure_answer.values[1]=prefix;
 closure_answer.values[2]=width;
 closure_answer.values[3]=offset;
 return 0;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
static int __init fault_load_oracle(void)
{
 for (unsigned function=0;function<2;function++) for (unsigned seed=0;seed<512;seed++) {
  struct request request={function,seed};write_closure_driver(&request);
  pr_info("FAULT_CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,
   closure_answer.result,closure_answer.untouched,closure_answer.values[0],
   closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
 }
 return 0;
}
late_initcall(fault_load_oracle);
#endif
