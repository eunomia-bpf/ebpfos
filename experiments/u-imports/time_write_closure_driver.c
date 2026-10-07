/* SPDX-License-Identifier: GPL-2.0-only */
/* Private exact-layout outputs for original Linux time-conversion closures. */
#include "types.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
_Static_assert(sizeof(struct timespec64)==SOURCE_SIZE_timespec64,"timespec layout");
_Static_assert(sizeof(struct tm)==SOURCE_SIZE_tm,"calendar layout");
_Static_assert(sizeof(struct tm)<=8*sizeof(unsigned long),"whole answer extent");
extern void set_normalized_timespec64(struct timespec64 *,long,long);
extern void time64_to_tm(long,int,struct tm *);
struct request { unsigned int function,seed; };
struct answer { int result; unsigned int untouched; unsigned long values[8]; };
struct answer closure_answer SEC(".bss.answer");
static struct {
  unsigned long before;
  struct timespec64 timespec;
  struct tm calendar;
  unsigned long after;
} storage;
SEC("syscall") int write_closure_driver(const struct request *request)
{
  unsigned int seed=request->seed&511;
  unsigned long guard=0xabc01234def56789UL^seed;
  long seconds=(long)(seed&127)*315576000L-2208988800L;
  long nanos=(long)(seed&7)*500000001L-2000000001L;
  int offset=(int)(seed>>7)*86401-129601;
  if (request->function>1) return 1;
  storage.before=storage.after=guard;
  __builtin_memset(&storage.timespec,0xa5,sizeof(storage.timespec));
  __builtin_memset(&storage.calendar,0xa5,sizeof(storage.calendar));
  __builtin_memset(closure_answer.values,0xa5,sizeof(closure_answer.values));
  if (!request->function) {
    set_normalized_timespec64(&storage.timespec,seconds,nanos);
#ifdef NATIVE_ORACLE
    long quotient=nanos/1000000000L,remainder=nanos%1000000000L;
    if (remainder<0) { --quotient; remainder+=1000000000L; }
    if (storage.timespec.tv_sec!=seconds+quotient || storage.timespec.tv_nsec!=remainder)
      return 1;
#endif
    __builtin_memcpy(closure_answer.values,&storage.timespec,sizeof(storage.timespec));
  } else {
    time64_to_tm(seconds,offset,&storage.calendar);
#ifdef NATIVE_ORACLE
    if (storage.calendar.tm_sec<0 || storage.calendar.tm_sec>59 ||
        storage.calendar.tm_min<0 || storage.calendar.tm_min>59 ||
        storage.calendar.tm_hour<0 || storage.calendar.tm_hour>23 ||
        storage.calendar.tm_mday<1 || storage.calendar.tm_mday>31 ||
        storage.calendar.tm_mon<0 || storage.calendar.tm_mon>11 ||
        storage.calendar.tm_wday<0 || storage.calendar.tm_wday>6 ||
        storage.calendar.tm_yday<0 || storage.calendar.tm_yday>365) return 1;
#endif
    __builtin_memcpy(closure_answer.values,&storage.calendar,sizeof(storage.calendar));
  }
  closure_answer.result=0;
  closure_answer.untouched=storage.before!=guard || storage.after!=guard;
  /* The unselected object and all padding must stay at their initial bytes. */
  for (unsigned int i=0;i<sizeof(storage.timespec);++i)
    if (request->function && ((unsigned char *)&storage.timespec)[i]!=0xa5)
      closure_answer.untouched=1;
  for (unsigned int i=0;i<sizeof(storage.calendar);++i)
    if (!request->function && ((unsigned char *)&storage.calendar)[i]!=0xa5)
      closure_answer.untouched=1;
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
