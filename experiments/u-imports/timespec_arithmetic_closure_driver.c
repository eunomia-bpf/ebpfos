/* SPDX-License-Identifier: GPL-2.0-only */
/* Original by-value time exports, with all private operands/results observed. */
#include "types.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
_Static_assert(sizeof(struct timespec64)==16,"source time layout");
extern struct timespec64 timespec64_add_safe(struct timespec64,struct timespec64);
extern struct timespec64 ns_to_timespec64(long);
extern void set_normalized_timespec64(struct timespec64 *,long,long);
struct request { unsigned int function,seed; };
struct answer { int result; unsigned int untouched; unsigned long values[16]; };
struct answer closure_answer SEC(".bss.answer");
SEC("syscall") int write_closure_driver(const struct request *request) {
  struct { unsigned long before; struct timespec64 lhs,rhs,sum; unsigned long after; } storage;
  unsigned int seed=request->seed&511;
  if (request->function>1) return 1;
  unsigned long guard=0xfedcba9876543210UL^seed;
  storage.before=storage.after=guard;
  long a=(long)seed*1000003L,b=(long)(511-seed)*2000003L;
  long an=((seed>>3)&15)*61728394L,bn=(seed>>7)*333333333L;
  if (!request->function) {
    switch (seed&7) {
    case 1: a=9223372036854775807L;b=0;an=bn=0;break;
    case 2: a=9223372036854775807L;b=1;break;
    case 3: a=9223372036854775806L;b=0;an=bn=999999999;break;
    case 4: a=9223372036854775806L;b=1;an=bn=999999999;break;
    case 5: a=b=4611686018427387903L;break;
    case 6: a=4611686018427387903L;b=4611686018427387905L;break;
    case 7: a=b=0;break;
    }
    set_normalized_timespec64(&storage.lhs,a,an);
    set_normalized_timespec64(&storage.rhs,b,bn);
    storage.sum=timespec64_add_safe(storage.lhs,storage.rhs);
  } else {
    a=((long)seed-256)*20000003L*1000000000L;
    switch (seed&15) {
    case 0: a=0;break;
    case 1: a=-1;break;
    case 2: a=1;break;
    case 3: a=-1000000000L;break;
    case 4: a=-1000000001L;break;
    case 5: a=-999999999L;break;
    case 6: a=1000000001L;break;
    case 7: a=9223372036854775807L;break;
    case 8: a=(-9223372036854775807L-1);break;
    }
    b=~a;
    storage.lhs=ns_to_timespec64(a);
    storage.rhs=ns_to_timespec64(b);
    storage.sum=ns_to_timespec64((long)seed*1000000001L);
  }
  const unsigned char *bytes=(const unsigned char *)&storage;
  for (unsigned int i=0;i<8;++i) {
    unsigned long word=0;
    for (unsigned int j=0;j<8;++j) word|=(unsigned long)bytes[8*i+j]<<(8*j);
    closure_answer.values[i]=word;
  }
  closure_answer.values[8]=a;closure_answer.values[9]=b;
  closure_answer.values[10]=an;closure_answer.values[11]=bn;
  closure_answer.values[12]=storage.sum.tv_sec;
  closure_answer.values[13]=storage.sum.tv_nsec;
  closure_answer.values[14]=seed;closure_answer.values[15]=request->function;
  closure_answer.result=0;
  closure_answer.untouched=storage.before!=guard || storage.after!=guard;
  return closure_answer.untouched;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
int main(void) {
  for (unsigned int function=0;function<2;++function)
    for (unsigned int seed=0;seed<512;++seed) {
      struct request request={function,seed};
      if (write_closure_driver(&request)) return 1;
      printf("CASE %u %u %d %u",function,seed,closure_answer.result,closure_answer.untouched);
      for (unsigned int i=0;i<16;++i) printf(" %lu",closure_answer.values[i]);
      puts("");
    }
  return 0;
}
#endif
