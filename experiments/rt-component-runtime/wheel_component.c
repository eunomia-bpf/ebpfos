/* SPDX-License-Identifier: GPL-2.0-only */
#include "wheel_component.h"
#ifndef RT_TIME_VARIANT
#define RT_TIME_VARIANT 1
#endif
extern int RT_WHEEL_SOURCE(unsigned long,unsigned long,unsigned long *);
#if defined(EBPFOS_LOAD_NATIVE_ORACLE) && RT_TIME_VARIANT==2
extern struct rt_wheel_record rt_wheel_owned;
extern volatile struct rt_wheel_hold rt_wheel_hold;
#else
struct rt_wheel_record rt_wheel_owned __attribute__((section(".data.wheel")))={7,3};
volatile struct rt_wheel_hold rt_wheel_hold __attribute__((section(".data.wheel.hold")))={0};
#endif
#ifdef EBPFOS_LOAD_NATIVE_ORACLE
extern long rt_wheel_native_loop(unsigned int,long (*)(unsigned int,void *),void *,unsigned long long);
#define wheel_loop rt_wheel_native_loop
#else
static long (*wheel_loop)(unsigned int,long (*)(unsigned int,void *),void *,unsigned long long)=(void *)181;
#endif
static long await_return(unsigned int ordinal,void *unused)
{
 (void)ordinal;(void)unused;
 for(unsigned i=0;i<128;++i)if(__sync_val_compare_and_swap(&rt_wheel_hold.stop,0,0))return 1;
 return 0;
}
__attribute__((section("syscall"),used)) int rt_wheel_entry(struct rt_wheel_request *request)
{
 request->before=RT_TIME_VARIANT;
 rt_wheel_owned.index=RT_WHEEL_SOURCE(request->expires,request->clock,&rt_wheel_owned.bucket_expiry);
 if(request->hold){
  __sync_val_compare_and_swap(&rt_wheel_hold.entered,0,1);wheel_loop(8388608,await_return,(void *)0,0);
  if(!__sync_val_compare_and_swap(&rt_wheel_hold.stop,0,0)){rt_wheel_hold.timed_out=1;return -110;}
 }
 request->result=rt_wheel_owned;request->after=RT_TIME_VARIANT;return 0;
}
char rt_wheel_license[] __attribute__((section("license"),used))="GPL";
