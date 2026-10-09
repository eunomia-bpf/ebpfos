/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request { unsigned function,seed; };
struct answer { int result;unsigned untouched;unsigned long values[4]; };
struct answer closure_answer SEC(".bss.answer");
/* Original module assembly, compiled natively or decoded by the MC reader.
 * The test deliberately has no persistent assembled source object. */
asm(".text\n.globl module_store32\n.type module_store32,@function\n"
    "module_store32: endbr64\nmovl %esi,(%rdi)\nmovl $-1,4(%rdi)\nretq\n"
    ".size module_store32,.-module_store32\n"
    ".globl module_store64\n.type module_store64,@function\n"
    "module_store64: endbr64\nmovq %rsi,(%rdi)\nmovq $-1,8(%rdi)\nretq\n"
    ".size module_store64,.-module_store64\n");
extern void module_store32(unsigned *memory,unsigned value);
extern void module_store64(unsigned long *memory,unsigned long value);
#define STORES(type,update) do { \
 type words[4]={(type)0xa579bd13UL,(type)~value,(type)value,(type)0x9e3779b97f4a7c15UL}; \
 update(&words[1],(type)value); \
 closure_answer.untouched=words[0]!=(type)0xa579bd13UL || \
     words[3]!=(type)0x9e3779b97f4a7c15UL; \
 for(unsigned i=0;i<4;++i) closure_answer.values[i]=words[i]; \
} while(0)
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511;
 unsigned long value=seed==0?0:seed==1?~0UL:seed<66?1UL<<(seed-2):
     (seed*0x9e3779b97f4a7c15UL)^0xdeadbeef071a3579UL;
 if(request->function) { STORES(unsigned long,module_store64); }
 else { STORES(unsigned,module_store32); }
 closure_answer.result=0;return 0;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
int main(void) {
 for(unsigned function=0;function<2;++function) for(unsigned seed=0;seed<512;++seed) {
  struct request request={function,seed};write_closure_driver(&request);
  printf("CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,
      closure_answer.result,closure_answer.untouched,closure_answer.values[0],
      closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
 }
 return 0;
}
#endif
