/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
/* Linux's own four-byte SMP lock-site annotation, not executable bytes. */
#define LOCK_SITE ".pushsection .smp_locks,\"a\"\n.balign 4\n.long 671f-.\n.popsection\n671:\n\tlock "
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");
SEC("syscall") int write_closure_driver(const struct request *request) {
  unsigned seed=request->seed&511;
  unsigned long initial=seed<64?1UL<<seed:seed<128?~(1UL<<(seed-64)):
      (seed*0x9e3779b97f4a7c15UL)^0xdeadbeef071a3579UL;
  unsigned long value=seed%4==0?initial:seed%4==1?~initial:seed%4==2?1UL:(1UL<<63);
  closure_answer.values[0]=initial;closure_answer.values[1]=value;
  closure_answer.values[2]=initial;
  if (!request->function) {
    unsigned char success;
    unsigned long expected=seed&1?initial:~initial;
    asm volatile(LOCK_SITE "cmpxchgq %3,%1"
        : "=@cce"(success), "+m"(closure_answer.values[2]), "+a"(expected)
        : "r"(value) : "memory");
    closure_answer.result=success;closure_answer.values[3]=expected;
  } else {
    asm volatile(LOCK_SITE "xaddq %0,%1"
        : "+r"(value), "+m"(closure_answer.values[2]) : : "memory");
    closure_answer.result=0;closure_answer.values[3]=value;
  }
  closure_answer.untouched=0;
  return 0;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
int main(void) {
  for (unsigned function=0;function<2;++function) for (unsigned seed=0;seed<512;++seed) {
    struct request request={function,seed};write_closure_driver(&request);
    printf("CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,
        closure_answer.result,closure_answer.untouched,closure_answer.values[0],
        closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
  }
  return 0;
}
#endif
