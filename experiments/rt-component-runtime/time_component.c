/* SPDX-License-Identifier: GPL-2.0-only */
#include "time_component.h"
#ifndef RT_TIME_VARIANT
#define RT_TIME_VARIANT 1
#endif
#ifdef RT_TIME_LAYOUT
#include "time_layout_types.h"
#if RT_TIME_VARIANT==2
#define RT_TIME_RECORD timespec64_v2
#define RT_TIME_OWNED rt_time_layout_new
#define RT_TIME_SECTION ".data.time.new"
#define RT_TIME_INITIAL {0,-3,7}
#else
#define RT_TIME_RECORD timespec64
#define RT_TIME_OWNED rt_time_layout_old
#define RT_TIME_SECTION ".data.time.old"
#define RT_TIME_INITIAL {-3,7}
#endif
#else
#define RT_TIME_RECORD timespec64
#define RT_TIME_OWNED rt_time_owned
#define RT_TIME_SECTION ".data.time"
#define RT_TIME_INITIAL {-3,7}
#endif
#if defined(RT_TIME_LAYOUT) && defined(EBPFOS_LOAD_NATIVE_ORACLE) && RT_TIME_VARIANT==2
/* Separate oracle: the original Linux function operates on its original type. */
extern void RT_TIME_SOURCE(struct timespec64 *,long long,long long);
static void normalize_original(struct timespec64_v2 *record,long long seconds,long long nanoseconds)
{struct timespec64 original;RT_TIME_SOURCE(&original,seconds,nanoseconds);record->tv_sec=original.tv_sec;record->tv_nsec=original.tv_nsec;}
#define RT_TIME_CALL normalize_original
#else
extern void RT_TIME_SOURCE(struct RT_TIME_RECORD *,long long,long long);
#define RT_TIME_CALL RT_TIME_SOURCE
#endif
#if defined(EBPFOS_LOAD_NATIVE_ORACLE) && (RT_TIME_VARIANT==2 || defined(RT_TIME_LAYOUT))
extern struct RT_TIME_RECORD RT_TIME_OWNED;
extern volatile struct rt_time_hold rt_time_hold;
#else
struct RT_TIME_RECORD RT_TIME_OWNED __attribute__((section(RT_TIME_SECTION)))=RT_TIME_INITIAL;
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
 RT_TIME_CALL(&RT_TIME_OWNED,request->seconds,request->nanoseconds);
 if(request->hold){
  __sync_val_compare_and_swap(&rt_time_hold.entered,0,1);
  time_loop(8388608,await_return,(void *)0,0);
  if(!__sync_val_compare_and_swap(&rt_time_hold.stop,0,0)){rt_time_hold.timed_out=1;return -110;}
 }
#ifdef RT_TIME_LAYOUT
 request->result.tv_sec=RT_TIME_OWNED.tv_sec;request->result.tv_nsec=RT_TIME_OWNED.tv_nsec;
#else
 request->result=RT_TIME_OWNED;
#endif
 request->after=RT_TIME_VARIANT;return 0;
}
char rt_time_license[] __attribute__((section("license"),used))="GPL";
