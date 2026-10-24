// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>
#define CHECK(x) do { checks++; if (!(x)) { fprintf(stderr,"coarse clock case %u check %u errno %d\n",index,checks,errno);return 1;} } while (0)
struct guarded_time { uint64_t before; struct timespec value; uint64_t after; };
static int valid(struct timespec t) { return t.tv_sec>=0&&t.tv_nsec>=0&&t.tv_nsec<1000000000; }
static int64_t ns(struct timespec t) { return (int64_t)t.tv_sec*1000000000+t.tv_nsec; }
static int get(clockid_t id,struct timespec *t) { return syscall(SYS_clock_gettime,id,t); }
int main(void) {
 struct timespec previous_mono={0};
 puts("case,checks,errors,seconds_bounds,monotonic_order,guarded_copy,unsupported_coarse,bad_pointer");
 for (unsigned index=0;index<64;index++) {
  unsigned checks=0;struct timespec real_start,mono_start,real_end,mono_end,res_real,res_mono;
  struct guarded_time real={.before=0x1122334455667788ULL,.after=0x8877665544332211ULL};
  struct guarded_time mono=real;
  struct {uint64_t before;long value;uint64_t after;} seconds={.before=real.before,.after=real.after};
  CHECK(syscall(SYS_clock_getres,CLOCK_REALTIME,&res_real)==0);
  CHECK(syscall(SYS_clock_getres,CLOCK_MONOTONIC,&res_mono)==0);
  CHECK(valid(res_real)&&valid(res_mono)&&ns(res_real)>0&&ns(res_real)<1000000000&&ns(res_mono)>0&&ns(res_mono)<1000000000);
  CHECK(get(CLOCK_REALTIME,&real_start)==0);CHECK(get(CLOCK_MONOTONIC,&mono_start)==0);
  long returned=syscall(SYS_time,&seconds.value);CHECK(returned>0&&returned==seconds.value);
  long without_pointer=syscall(SYS_time,NULL);CHECK(without_pointer>=returned);
  CHECK(get(CLOCK_REALTIME,&real.value)==0);CHECK(get(CLOCK_MONOTONIC,&mono.value)==0);
  CHECK(get(CLOCK_MONOTONIC,&mono_end)==0);CHECK(get(CLOCK_REALTIME,&real_end)==0);
  CHECK(valid(real_start)&&valid(real_end)&&valid(mono_start)&&valid(mono_end)&&valid(real.value)&&valid(mono.value));
  CHECK(real.before==0x1122334455667788ULL&&real.after==0x8877665544332211ULL);
  CHECK(mono.before==0x1122334455667788ULL&&mono.after==0x8877665544332211ULL);
  CHECK(seconds.before==0x1122334455667788ULL&&seconds.after==0x8877665544332211ULL);
  CHECK(real_start.tv_sec<=returned&&without_pointer<=real_end.tv_sec);
  CHECK(ns(real_start)<=ns(real.value)&&ns(real.value)<=ns(real_end));
  CHECK(ns(mono_start)<=ns(mono.value)&&ns(mono.value)<=ns(mono_end));
  CHECK(ns(previous_mono)<=ns(mono.value));previous_mono=mono.value;
  errno=0;CHECK(get(CLOCK_REALTIME_COARSE,&real.value)==-1&&errno==EINVAL);
  errno=0;CHECK(get(CLOCK_MONOTONIC_COARSE,&mono.value)==-1&&errno==EINVAL);
  errno=0;CHECK(syscall(SYS_clock_getres,CLOCK_REALTIME_COARSE,&res_real)==-1&&errno==EINVAL);
  errno=0;CHECK(syscall(SYS_clock_getres,CLOCK_MONOTONIC_COARSE,&res_mono)==-1&&errno==EINVAL);
  errno=0;CHECK(get((clockid_t)-1,&real.value)==-1&&errno==EINVAL);
  errno=0;CHECK(get(CLOCK_REALTIME,(void*)1)==-1&&errno==EFAULT);
  errno=0;CHECK(get(CLOCK_MONOTONIC,(void*)1)==-1&&errno==EFAULT);
  errno=0;CHECK(syscall(SYS_time,(void*)1)==-1&&errno==EFAULT);
  printf("%u,%u,0,1,1,1,1,1\n",index,checks);
 }
 return 0;
}
