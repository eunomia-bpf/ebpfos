/* SPDX-License-Identifier: GPL-2.0-only */
#include "time_component.h"
#ifndef RT_TIME_VARIANT
#define RT_TIME_VARIANT 1
#endif
extern void RT_TIME_SOURCE(struct timespec64 *,long long,long long);
#if defined(EBPFOS_LOAD_NATIVE_ORACLE) && RT_TIME_VARIANT==2
extern struct timespec64 rt_time_owned;
extern volatile struct rt_time_hold rt_time_hold;
#else
struct timespec64 rt_time_owned __attribute__((section(".data.time")))={-3,7};
volatile struct rt_time_hold rt_time_hold __attribute__((section(".data.time.hold")))={0};
#endif
#ifdef EBPFOS_LOAD_NATIVE_ORACLE
extern long rt_time_native_loop(unsigned int,long (*)(unsigned int,void *),void *,unsigned long long);
#define time_loop rt_time_native_loop
#else
static long (*time_loop)(unsigned int,long (*)(unsigned int,void *),void *,unsigned long long)=(void *)181;
#endif
static long await_return(unsigned int ordinal,void *unused)
{
 (void)ordinal;(void)unused;
 for(unsigned i=0;i<128;++i)if(__sync_val_compare_and_swap(&rt_time_hold.stop,0,0))return 1;
 return 0;
}
__attribute__((section("syscall"),used)) int rt_time_entry(struct rt_time_request *request)
{
 request->before=RT_TIME_VARIANT;
 RT_TIME_SOURCE(&rt_time_owned,request->seconds,request->nanoseconds);
 if(request->hold){
  __sync_val_compare_and_swap(&rt_time_hold.entered,0,1);
  time_loop(8388608,await_return,(void *)0,0);
  if(!__sync_val_compare_and_swap(&rt_time_hold.stop,0,0)){rt_time_hold.timed_out=1;return -110;}
 }
 request->result=rt_time_owned;request->after=RT_TIME_VARIANT;return 0;
}
char rt_time_license[] __attribute__((section("license"),used))="GPL";
