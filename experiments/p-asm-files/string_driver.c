/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
extern void *__memcpy(void *,const void *,unsigned long) __attribute__((noinline));
extern void copy_page(void *,const void *) __attribute__((noinline));
struct request {unsigned int function,seed;};
struct answer {int result;unsigned int untouched;unsigned long values[1024];};
volatile struct answer closure_answer SEC(".bss.answer");
static union {unsigned char bytes[4096];unsigned long words[512];} destination,source;
SEC("syscall") int write_closure_driver(const struct request *request) {
  unsigned int seed=request->seed&511;
#pragma clang loop unroll(disable)
  for (unsigned int i=0;i<512;++i) {
    destination.words[i]=((unsigned long)i*0x0102030405060708UL)^((unsigned long)seed*0x0101010101010101UL)^0xa5a5a5a5a5a5a5a5UL;
    source.words[i]=((unsigned long)i*0x0807060504030201UL)^((unsigned long)seed*0x1717171717171717UL)^0x5a5a5a5a5a5a5a5aUL;
  }
  unsigned int dst=8+((seed>>4)&7),src=8+(seed&7),len=seed%97;
  int result=0;
  if (request->function) copy_page(destination.bytes,source.bytes);
  else result=__memcpy(destination.bytes+dst,source.bytes+src,len)!=destination.bytes+dst;
  closure_answer.result=result;closure_answer.untouched=0;
#pragma clang loop unroll(disable)
  for (unsigned int i=0;i<512;++i) {
    closure_answer.values[i]=destination.words[i];
    closure_answer.values[512+i]=source.words[i];
  }
  return result;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
int main(void) {
  for (unsigned int function=0;function<2;++function)
    for (unsigned int seed=0;seed<512;++seed) {
      struct request request={function,seed};if (write_closure_driver(&request)) return 1;
      printf("CASE %u %u %d %u",function,seed,closure_answer.result,closure_answer.untouched);
      for (unsigned int i=0;i<1024;++i) printf(" %lu",closure_answer.values[i]);
      puts("");
    }
  return 0;
}
#endif
