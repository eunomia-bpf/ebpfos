/* SPDX-License-Identifier: GPL-2.0-only */
/* Original RTC producer/consumers, with private exact source-layout storage. */
#include "types.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
_Static_assert(sizeof(struct rtc_time)==SOURCE_SIZE_rtc_time,"RTC layout");
_Static_assert(sizeof(struct rtc_time)==9*sizeof(int),"whole state comparison");
extern void rtc_time64_to_tm(long,struct rtc_time *);
extern long rtc_tm_to_time64(struct rtc_time *);
extern int rtc_valid_tm(struct rtc_time *);
struct request { unsigned int function,seed; };
struct answer { int result; unsigned int untouched; unsigned long values[8]; };
struct answer closure_answer SEC(".bss.answer");
static struct {
  unsigned long before;
  struct rtc_time calendar;
  unsigned long after;
} storage;
SEC("syscall") int write_closure_driver(const struct request *request)
{
  unsigned int seed=request->seed&511;
  unsigned long guard=0xabc01234def56789UL^seed;
  /* Twenty-year steps and 23-day offsets exercise all calendar months. */
  long seconds=(long)(seed&31)*631152000L-2208988800L+
      (long)(seed>>5)*2000003L+(long)(seed&3)*59L;
  switch (seed) {
  case 0: seconds=0; break;
  case 1: seconds=-1; break;
  case 2: seconds=951782399L; break;  /* 2000 February leap-day boundary */
  case 3: seconds=951782400L; break;
  case 4: seconds=951868800L; break;
  case 5: seconds=4107542400L; break; /* 2100 March, non-leap century */
  case 6: seconds=-2203891200L; break; /* 1900 March, non-leap century */
  case 7: seconds=253402300799L; break; /* 9999 December 31 */
  }
  if (request->function>1) return 1;
  __builtin_memset(&storage,0xa5,sizeof(storage));
  storage.before=storage.after=guard;
  rtc_time64_to_tm(seconds,&storage.calendar);
  __builtin_memset(closure_answer.values,0xa5,sizeof(closure_answer.values));
  long roundtrip=rtc_tm_to_time64(&storage.calendar);
  closure_answer.values[0]=(unsigned long)roundtrip;
  if (roundtrip!=seconds) return 1;
  int valid=rtc_valid_tm(&storage.calendar);
  closure_answer.values[1]=(unsigned long)(long)valid;
  if (valid!=(seconds<0 ? -22 : 0)) return 1;
  if (request->function) {
    /* Each invalid path consumes an object built by the source export. */
    switch (seed&7) {
    case 0: storage.calendar.tm_mon=12; break;
    case 1: storage.calendar.tm_mon=-1; break;
    case 2: storage.calendar.tm_mday=0; break;
    case 3: storage.calendar.tm_mday=32; break;
    case 4: storage.calendar.tm_hour=24; break;
    case 5: storage.calendar.tm_min=60; break;
    case 6: storage.calendar.tm_sec=60; break;
    case 7: storage.calendar.tm_year=69; break;
    }
    valid=rtc_valid_tm(&storage.calendar);
    if (valid!=-22) return 1;
  }
  closure_answer.result=valid;
  /* Preserve every output byte and the sentinel tail, not selected fields. */
  __builtin_memcpy(&closure_answer.values[2],&storage.calendar,sizeof(storage.calendar));
  closure_answer.untouched=storage.before!=guard || storage.after!=guard;
  for (unsigned int i=__builtin_offsetof(__typeof__(storage),calendar)+sizeof(storage.calendar);
       i<__builtin_offsetof(__typeof__(storage),after);++i)
    if (((unsigned char *)&storage)[i]!=0xa5) closure_answer.untouched=1;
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
