/* SPDX-License-Identifier: GPL-2.0-only */
/* Actual image-matching module-assembly bodies, not replacement code. */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
extern void int3_selftest_callee(unsigned int *) __attribute__((noinline));
struct request {unsigned int function,seed;};
struct answer {int result;unsigned int untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");
SEC("syscall") int write_closure_driver(const struct request *request) {
  unsigned int words[8];unsigned int seed=request->seed&511;
  for (unsigned int i=0;i<8;++i) words[i]=(seed*0x01010101U)^(i*0x1234567U)^0xa5a5a5a5U;
  unsigned int index=request->function ? seed&7 : (seed>>3)&7;
  int3_selftest_callee(&words[index]);
  for (unsigned int i=0;i<4;++i)
    closure_answer.values[i]=(unsigned long)words[2*i]|((unsigned long)words[2*i+1]<<32);
  closure_answer.result=closure_answer.untouched=0;
  return 0;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
int main(void) {
  for (unsigned int function=0;function<2;++function)
    for (unsigned int seed=0;seed<512;++seed) {
      struct request request={function,seed};
      if (write_closure_driver(&request)) return 1;
      printf("CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,
        closure_answer.result,closure_answer.untouched,closure_answer.values[0],
        closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
    }
  return 0;
}
#endif
