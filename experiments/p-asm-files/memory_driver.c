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
#ifdef MEMORY_OVERLAP
extern void *memset(void *,int,unsigned long) __attribute__((noinline));
#define MEMORY_BYTES 1024
#define MEMORY_ANSWER_WORDS 256
#else
#define MEMORY_BYTES 128
#define MEMORY_ANSWER_WORDS 32
#endif
struct request {unsigned int function,seed;};
struct answer {int result;unsigned int untouched;unsigned long values[MEMORY_ANSWER_WORDS];};
struct answer closure_answer SEC(".bss.answer");
#ifndef MEMORY_ALIGNMENT
#define MEMORY_ALIGNMENT 8
#endif
union {unsigned char bytes[MEMORY_BYTES];unsigned long words[MEMORY_BYTES/8];}
  destination __attribute__((aligned(MEMORY_ALIGNMENT))),source __attribute__((aligned(MEMORY_ALIGNMENT)));
SEC("syscall") int write_closure_driver(const struct request *request) {
  unsigned int seed=request->seed&511;
#ifdef MEMORY_COPY_ONLY
  seed+=(request->function&1)*512;
#endif
#ifdef MEMORY_OVERLAP
  unsigned int len=(seed*97)%769;
  if(seed<8) len=seed;
  unsigned int dst=128+((seed>>4)&15),src=128+(seed&15);
  unsigned overlap=(seed>>6)&3;
  if(overlap==1) dst=src;
  if(overlap==2) dst=src+16;
  if(overlap==3) src=dst+16;
  // Equal low address bytes select the original MOVSQ fast paths. Include
  // overlapping forward and backward transfers long enough to reach them.
  if((overlap==2 || overlap==3) && (seed&32)) {
    len=704;
    if(overlap==2) {src=seed&15;dst=src+256;}
    else {dst=seed&15;src=dst+256;}
  }
#else
  unsigned int len=seed%97;
  unsigned int dst=8+((seed>>4)&7),src=8+(seed&7);
#endif
  for (unsigned int i=0;i<MEMORY_BYTES;++i) {
    destination.bytes[i]=(i*3+seed*7)^0xa5;
    source.bytes[i]=(i*17+seed*11)^0x5a;
  }
#ifdef MEMORY_OVERLAP
  void *result=request->function?
      ((seed&1)?memset_orig(destination.bytes+dst,seed,len):memset(destination.bytes+dst,seed,len)):
      MEMORY_COPY_SYMBOL(destination.bytes+dst,(overlap?destination.bytes:source.bytes)+src,len);
#else
  void *result=
#ifdef MEMORY_SET_ONLY
      memset_orig(destination.bytes+dst,seed,len);
#elif defined(MEMORY_COPY_ONLY)
      MEMORY_COPY_SYMBOL(destination.bytes+dst,source.bytes+src,len);
#else
      request->function?memset_orig(destination.bytes+dst,seed,len):
      MEMORY_COPY_SYMBOL(destination.bytes+dst,source.bytes+src,len);
#endif
#endif
  closure_answer.result=result!=destination.bytes+dst;
  closure_answer.untouched=0;
#ifdef MEMORY_OVERLAP
  // Export every byte; the orchestration compares it against the independent
  // memory-operation calculation and the separate native guest's result.
  for(unsigned i=0;i<MEMORY_BYTES/8;++i) {
    closure_answer.values[i]=destination.words[i];
    closure_answer.values[MEMORY_BYTES/8+i]=source.words[i];
  }
#else
  for (unsigned int i=0;i<16;++i) {
    closure_answer.values[i]=destination.words[i];
    closure_answer.values[16+i]=source.words[i];
  }
#endif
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
      for (unsigned int i=0;i<MEMORY_ANSWER_WORDS;++i) printf(" %lu",closure_answer.values[i]);
      puts("");
    }
  return 0;
}
#endif
