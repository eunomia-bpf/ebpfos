/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
#ifndef MEMORY_COPY_SYMBOL
#define MEMORY_COPY_SYMBOL memcpy_orig
#endif
extern void *MEMORY_COPY_SYMBOL(void *,const void *,unsigned long) __attribute__((noinline));
extern void *memset_orig(void *,int,unsigned long) __attribute__((noinline));
struct request {unsigned int function,seed;};
struct answer {int result;unsigned int untouched;unsigned long values[32];};
struct answer closure_answer SEC(".bss.answer");
#ifndef MEMORY_ALIGNMENT
#define MEMORY_ALIGNMENT 8
#endif
union {unsigned char bytes[128];unsigned long words[16];}
  destination __attribute__((aligned(MEMORY_ALIGNMENT))),source __attribute__((aligned(MEMORY_ALIGNMENT)));
SEC("syscall") int write_closure_driver(const struct request *request) {
  unsigned int seed=request->seed&511;
#ifdef MEMORY_COPY_ONLY
  seed+=(request->function&1)*512;
#endif
  unsigned int len=seed%97;
  unsigned int dst=8+((seed>>4)&7),src=8+(seed&7);
  for (unsigned int i=0;i<128;++i) {
    destination.bytes[i]=(i*3+seed*7)^0xa5;
    source.bytes[i]=(i*17+seed*11)^0x5a;
  }
  void *result=
#ifdef MEMORY_SET_ONLY
      memset_orig(destination.bytes+dst,seed,len);
#elif defined(MEMORY_COPY_ONLY)
      MEMORY_COPY_SYMBOL(destination.bytes+dst,source.bytes+src,len);
#else
      request->function?memset_orig(destination.bytes+dst,seed,len):
      MEMORY_COPY_SYMBOL(destination.bytes+dst,source.bytes+src,len);
#endif
  closure_answer.result=result!=destination.bytes+dst;
  closure_answer.untouched=0;
  for (unsigned int i=0;i<16;++i) {
    closure_answer.values[i]=destination.words[i];
    closure_answer.values[16+i]=source.words[i];
  }
  return closure_answer.result;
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
