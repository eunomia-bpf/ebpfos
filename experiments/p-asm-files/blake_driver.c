/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
#ifndef BLAKE_SYMBOL
#define BLAKE_SYMBOL blake2s_compress_ssse3
#endif
extern void BLAKE_SYMBOL(void *,const void *,unsigned long,unsigned int) __attribute__((noinline));
struct request {unsigned int function,seed;};
struct answer {int result;unsigned int untouched;unsigned long values[48];};
volatile struct answer closure_answer SEC(".bss.answer");
static union {unsigned int fields[32];unsigned long words[16];} state __attribute__((aligned(16)));
static union {unsigned char bytes[256];unsigned long words[32];} source;
SEC("syscall") int write_closure_driver(const struct request *request) {
  unsigned int seed=(request->seed&511)+((request->function&1)*512);
#pragma clang loop unroll(disable)
  for (unsigned int i=0;i<16;++i)
    state.words[i]=((unsigned long)i*0x0102030405060708UL)^((unsigned long)seed*0x1717171717171717UL)^0xa5a5a5a5a5a5a5a5UL;
#pragma clang loop unroll(disable)
  for (unsigned int i=0;i<32;++i)
    source.words[i]=((unsigned long)i*0x0807060504030201UL)^((unsigned long)seed*0x0101010101010101UL)^0x5a5a5a5a5a5a5a5aUL;
  state.fields[8]=0xffffffffU-seed;
  state.fields[9]=seed*0x1010101U;
  state.fields[10]=(seed&1)?0xffffffffU:0;
  state.fields[11]=(seed&2)?0xffffffffU:0;
  unsigned int choice=(seed>>2)&3;
  unsigned int inc=choice==0?0:choice==1?1:choice==2?64:0xffffffffU;
  BLAKE_SYMBOL(&state,source.bytes,1+(seed&3),inc);
  closure_answer.result=0;closure_answer.untouched=0;
#pragma clang loop unroll(disable)
  for (unsigned int i=0;i<16;++i) closure_answer.values[i]=state.words[i];
#pragma clang loop unroll(disable)
  for (unsigned int i=0;i<32;++i) closure_answer.values[16+i]=source.words[i];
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
      for (unsigned int i=0;i<48;++i) printf(" %lu",closure_answer.values[i]);
      puts("");
    }
  return 0;
}
#endif
