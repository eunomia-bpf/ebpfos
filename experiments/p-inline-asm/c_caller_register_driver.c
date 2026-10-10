/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");
extern unsigned long c_count_leaf1(unsigned long,unsigned long,unsigned);
extern unsigned long c_count_leaf2(unsigned long,unsigned long,unsigned);
/* The wrappers deliberately forward an i32 argument through ordinary C
 * calls. Only the decoded native call sites establish its full register. */
__attribute__((noinline)) unsigned long c_count_forward1(unsigned long a,unsigned long b,unsigned count) {
 return c_count_leaf1(a,b,count);
}
__attribute__((noinline)) unsigned long c_count_forward2(unsigned long a,unsigned long b,unsigned count) {
 return c_count_leaf2(a,b,count);
}
/* Exported source entries with no observed native caller retain unknown
 * register high halves. Their calls must stay bound to the original entry;
 * only the proven driver contexts can use a lifted variant. */
__attribute__((noinline)) unsigned long c_count_unknown1(unsigned long a,unsigned long b,unsigned count) {
 return c_count_leaf1(a,b,count);
}
__attribute__((noinline)) unsigned long c_count_unknown2(unsigned long a,unsigned long b,unsigned count) {
 return c_count_leaf2(a,b,count);
}
SEC("syscall") __attribute__((noinline)) int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511;
 unsigned count=seed==0?0:seed==1?~0U:seed<34?1U<<(seed-2):seed*0x9e3779b9U;
 unsigned long first=0xabcdeffedcba0123UL^(seed*0x100010101UL),second=first+0x78123451UL;
 unsigned long value=request->function?c_count_forward2(first,second,count):c_count_forward1(first,second,count);
 closure_answer.values[0]=value;closure_answer.values[1]=count;
 closure_answer.values[2]=first;closure_answer.values[3]=second;
 closure_answer.result=0;closure_answer.untouched=0;
 return 0;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
int main(void) {
 for(unsigned function=0;function<2;++function)for(unsigned seed=0;seed<512;++seed) {
  struct request request={function,seed};write_closure_driver(&request);
  printf("CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,closure_answer.result,
   closure_answer.untouched,closure_answer.values[0],closure_answer.values[1],
   closure_answer.values[2],closure_answer.values[3]);
 }
 return 0;
}
#endif
