/* SPDX-License-Identifier: GPL-2.0-only */
/* The oracle links the configured Linux .S object; BPF links its lifted IR. */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name), used))
#if defined(REGISTER_ARGUMENTS) && !defined(NATIVE_ORACLE)
/* Whole-batch exports retain the constraint-bound stack input. The compiler
 * proves that its result is unchanged and reconstructs that caller output. */
extern unsigned int __sw_hweight32(unsigned int,unsigned long) __attribute__((noinline));
extern unsigned long __sw_hweight64(unsigned long,unsigned long) __attribute__((noinline));
#define COUNT32(v) __sw_hweight32(v,(v)^0x7318273645abcdefUL)
#define COUNT64(v) __sw_hweight64(v,(v)^0x7318273645abcdefUL)
#else
extern unsigned int __sw_hweight32(unsigned int) __attribute__((noinline));
extern unsigned long __sw_hweight64(unsigned long) __attribute__((noinline));
#define COUNT32(v) __sw_hweight32(v)
#define COUNT64(v) __sw_hweight64(v)
#endif
struct request {unsigned int function,seed;};
struct answer {int result;unsigned int untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");
SEC("syscall") int write_closure_driver(const struct request *request) {
  unsigned int seed=request->seed&511;
  unsigned long value=seed;
  if (seed<64) value=1UL<<seed;
  else if (seed<128) value=~(1UL<<(seed-64));
  else if (seed==128) value=0;
  else if (seed==129) value=~0UL;
  else {
    value=(value^0x123456789abcdef0UL)*0x9e3779b97f4a7c15UL;
    value=(value^(value>>29))*0xbf58476d1ce4e5b9UL;
    value^=value>>31;
  }
  closure_answer.result=request->function ? COUNT64(value) : COUNT32(value);
  closure_answer.untouched=0;
  closure_answer.values[0]=value;
  closure_answer.values[1]=closure_answer.values[2]=closure_answer.values[3]=0;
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
