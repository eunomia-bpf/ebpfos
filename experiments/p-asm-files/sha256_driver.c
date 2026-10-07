/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
#ifndef SHA256_SYMBOL
#define SHA256_SYMBOL sha256_ni_transform
#endif
extern void SHA256_SYMBOL(void *,const void *,unsigned long) __attribute__((noinline));
struct request {unsigned int function,seed;};
struct answer {int result;unsigned int untouched;unsigned long values[32];};
struct answer closure_answer SEC(".bss.answer");
static union {unsigned char bytes[128];unsigned long words[16];} state,source;
SEC("syscall") int write_closure_driver(const struct request *request) {
  unsigned int seed=(request->seed&511)+((request->function&1)*512);
#pragma clang loop unroll(disable)
  for (unsigned int i=0;i<16;++i) {
    state.words[i]=((unsigned long)i*0x0102030405060708UL)^((unsigned long)seed*0x1717171717171717UL)^0xa5a5a5a5a5a5a5a5UL;
    source.words[i]=((unsigned long)i*0x0807060504030201UL)^((unsigned long)seed*0x0101010101010101UL)^0x5a5a5a5a5a5a5a5aUL;
  }
  SHA256_SYMBOL(state.bytes+8+((seed>>2)&7),source.bytes,1+(seed&1));
  closure_answer.result=0;closure_answer.untouched=0;
#pragma clang loop unroll(disable)
  for (unsigned int i=0;i<16;++i) {
    closure_answer.values[i]=state.words[i];
    closure_answer.values[16+i]=source.words[i];
  }
  return 0;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
int main(void) {
  for (unsigned int function=0;function<2;++function)
    for (unsigned int seed=0;seed<512;++seed) {
      struct request request={function,seed};if (write_closure_driver(&request)) return 1;
      printf("CASE %u %u %d %u",function,seed,closure_answer.result,closure_answer.untouched);
      for (unsigned int i=0;i<32;++i) printf(" %lu",closure_answer.values[i]);
      puts("");
    }
  return 0;
}
#endif
