/* SPDX-License-Identifier: GPL-2.0-only */
/* Caller-owned aggregate storage, using the C++-selected explicit result ABI. */
#include "types.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
_Static_assert(sizeof(struct rtc_time)==36,"source aggregate layout");
extern void rtc_ktime_to_tm(struct rtc_time *result,long nanoseconds);
extern void rtc_time64_to_tm(long seconds,struct rtc_time *result);
struct request { unsigned int function,seed; };
struct answer { int result; unsigned int untouched; unsigned long values[8]; };
struct answer closure_answer SEC(".bss.answer");
SEC("syscall") int write_closure_driver(const struct request *request)
{
  unsigned int seed=request->seed&511;
  if (request->function>1) return 1;
  long ns=((long)seed-256)*20000003L*1000000000L;
  switch (seed&3) {
  case 0: ns+=1; break;
  case 1: ns-=1; break;
  case 2: ns+=999999999L; break;
  }
  if (request->function) {
    switch (seed&15) {
    case 0: ns=0; break;
    case 1: ns=-1; break;
    case 2: ns=1; break;
    case 3: ns=-1000000000L; break;
    case 4: ns=-1000000001L; break;
    case 5: ns=-999999999L; break;
    case 6: ns=1000000001L; break;
    case 7: ns=9223372036854775807L; break;
    case 8: ns=(-9223372036854775807L-1); break;
    case 9: ns=951782399999999999L; break;
    case 10: ns=951782400000000000L; break;
    case 11: ns=4107542399999999999L; break;
    case 12: ns=-2203891200000000001L; break;
    }
  }
  /* This independently specifies ceiling, including negative sub-seconds. */
  unsigned long magnitude=ns<0 ? 0UL-(unsigned long)ns : (unsigned long)ns;
  long seconds=(long)(magnitude/1000000000UL);
  if (ns<0) seconds=-seconds;
  else if (magnitude%1000000000UL) ++seconds;
  unsigned long guard=0xabc01234def56789UL^seed;
  struct {
    unsigned long before;
    struct rtc_time calendar;
    unsigned long after;
  } storage;
  struct rtc_time expected;
  __builtin_memset(&storage,0xa5,sizeof(storage));
  storage.before=storage.after=guard;
  rtc_ktime_to_tm(&storage.calendar,ns);
  rtc_time64_to_tm(seconds,&expected);
  for (unsigned int i=0;i<sizeof(expected);++i)
    if (((unsigned char *)&storage.calendar)[i]!=((unsigned char *)&expected)[i]) return 1;
  closure_answer.result=0;
  closure_answer.untouched=storage.before!=guard || storage.after!=guard;
  for (unsigned int i=__builtin_offsetof(__typeof__(storage),calendar)+sizeof(storage.calendar);
       i<__builtin_offsetof(__typeof__(storage),after);++i)
    if (((unsigned char *)&storage)[i]!=0xa5) closure_answer.untouched=1;
  __builtin_memset(closure_answer.values,0xa5,sizeof(closure_answer.values));
  closure_answer.values[0]=(unsigned long)ns;
  closure_answer.values[1]=(unsigned long)seconds;
  __builtin_memcpy(&closure_answer.values[2],&storage.calendar,sizeof(storage.calendar));
  return closure_answer.untouched;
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
      printf("CASE %u %u %d %u",function,seed,closure_answer.result,closure_answer.untouched);
      for (unsigned int i=0;i<8;++i) printf(" %lu",closure_answer.values[i]);
      puts("");
    }
  return 0;
}
#endif
