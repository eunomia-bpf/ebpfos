/* SPDX-License-Identifier: GPL-2.0-only */
/* Original increment/decrement bodies; private numeric state, not ownership. */
#include "types.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
_Static_assert(sizeof(refcount_t)==SOURCE_SIZE_refcount_t,"source layout");
_Static_assert(sizeof(refcount_t)==4,"canonical counter width");
_Static_assert(__builtin_offsetof(refcount_t,refs.counter)==SOURCE_OFFSET_refcount_t_refs,
    "source counter offset");
extern void source_refcount_inc(refcount_t *) __asm__("refcount_inc.3570");
extern _Bool refcount_dec_if_one(refcount_t *);
struct request { unsigned int function,seed; };
struct answer { int result; unsigned int untouched; unsigned long values[4]; };
struct answer closure_answer SEC(".bss.answer");
static struct { unsigned long before; refcount_t ref; unsigned int padding; unsigned long after; } storage;
static const unsigned int states[]={
  0,1,2,3,0x3fffffffU,0x40000000U,0x7ffffffeU,0x7fffffffU,
  0x80000000U,0x80000001U,0xbfffffffU,0xc0000000U,
  0xc0000001U,0xdfffffffU,0xfffffffeU,0xffffffffU
};
SEC("syscall") int write_closure_driver(const struct request *request)
{
  unsigned int seed=request->seed&511;
  /* Neighboring unsigned bit patterns, including zero and wrap boundaries. */
  unsigned int initial=states[seed&15]+((seed>>4)&31);
  unsigned int intermediate;
  unsigned long guard=0x123456789abcdef0UL^seed;
  storage.before=storage.after=guard;
  storage.padding=0xfeedcafeU^seed;
  storage.ref.refs.counter=(int)initial;
  if (request->function==0) {
    source_refcount_inc(&storage.ref);
    intermediate=(unsigned int)storage.ref.refs.counter;
    closure_answer.result=refcount_dec_if_one(&storage.ref);
  } else if (request->function==1) {
    closure_answer.result=refcount_dec_if_one(&storage.ref);
    intermediate=(unsigned int)storage.ref.refs.counter;
    source_refcount_inc(&storage.ref);
  } else return 1;
  closure_answer.untouched=storage.before!=guard || storage.after!=guard ||
      storage.padding!=(0xfeedcafeU^seed);
  closure_answer.values[0]=(unsigned int)storage.ref.refs.counter;
  closure_answer.values[1]=intermediate;
  closure_answer.values[2]=initial;
  closure_answer.values[3]=guard;
  return closure_answer.untouched ? 1 : 0;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
int main(void)
{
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
