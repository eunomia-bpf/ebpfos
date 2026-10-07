/* SPDX-License-Identifier: GPL-2.0-only */
/* Private counters, not owned file objects or a destructor/lifetime model. */
#include "types.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
_Static_assert(sizeof(file_ref_t)==SOURCE_SIZE_file_ref_t,"source counter size");
_Static_assert(sizeof(file_ref_t)==8,"canonical 64-bit counter");
_Static_assert(__builtin_offsetof(file_ref_t,refcnt.counter)==SOURCE_OFFSET_file_ref_t_refcnt,
    "source counter offset");
extern _Bool __file_ref_put(file_ref_t *,unsigned long);
/* The canonical LTO body has optimized the always-false return to void. */
extern void __file_ref_put_badval(file_ref_t *,unsigned long);
struct request { unsigned int function,seed; };
struct answer { int result; unsigned int untouched; unsigned long values[4]; };
struct answer closure_answer SEC(".bss.answer");
static struct {
  unsigned long before[2]; file_ref_t ref; unsigned long after[2];
} counter;
static const unsigned long states[]={
  0,1,2,0x7ffffffffffffffeUL,0x7fffffffffffffffUL,
  0x8000000000000000UL,0x8000000000000001UL,0xa000000000000000UL,
  0xbfffffffffffffffUL,0xc000000000000000UL,0xc000000000000001UL,
  0xdfffffffffffffffUL,0xe000000000000000UL,0xe000000000000001UL,
  0xfffffffffffffffeUL,0xffffffffffffffffUL
};
SEC("syscall") int write_closure_driver(const struct request *request) {
  unsigned int seed=request->seed&511;
  unsigned long guard=0xfedcba9876543210UL^seed;
  unsigned long count=states[seed&15];
  /* Equal and unequal observations model both outcomes of the source CAS.
   * They are not a claim about concurrent execution or reclamation. */
  unsigned long initial=seed&256 ? count : states[(seed>>4)&15];
  counter.before[0]=counter.before[1]=counter.after[0]=counter.after[1]=guard;
  counter.ref.refcnt.counter=initial;
  if (request->function==0) closure_answer.result=__file_ref_put(&counter.ref,count);
  else if (request->function==1) {
    __file_ref_put_badval(&counter.ref,count); closure_answer.result=0;
  } else return 1;
  closure_answer.untouched=counter.before[0]!=guard || counter.before[1]!=guard ||
      counter.after[0]!=guard || counter.after[1]!=guard;
  closure_answer.values[0]=counter.ref.refcnt.counter;
  closure_answer.values[1]=count;
  closure_answer.values[2]=initial;
  closure_answer.values[3]=guard;
  return closure_answer.untouched ? 1 : 0;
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
