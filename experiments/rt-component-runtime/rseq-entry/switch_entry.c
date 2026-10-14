/* SPDX-License-Identifier: GPL-2.0-only */
/* Test entry instrumentation only; original Linux source is linked separately. */
#include "rseq_types.h"
#ifndef RT_RSEQ_VARIANT
#define RT_RSEQ_VARIANT 1
#endif
#ifndef RT_RSEQ_SOURCE
#define RT_RSEQ_SOURCE __x64_sys_rseq
#endif
extern long RT_RSEQ_SOURCE(const struct pt_regs *);
struct rt_rseq_switch_observations {unsigned long long entered,calls,completed,bad;};
struct rt_rseq_switch_hold {unsigned long long tid,entered,stop,timed_out,first,last;};
struct rt_rseq_switch_observations rt_rseq_switch_observations;
volatile struct rt_rseq_switch_hold rt_rseq_switch_hold __attribute__((section(".data.hold")))={0};
static unsigned long long (*task_id)(void)=(void *)14;
static long (*wait_loop)(unsigned,long (*)(unsigned,void *),void *,unsigned long long)=(void *)181;
static long wait_return(unsigned index,void *unused)
{
 (void)index;(void)unused;
 for(unsigned i=0;i<128;++i)if(__sync_val_compare_and_swap(&rt_rseq_switch_hold.stop,0,0))return 1;
 return 0;
}
__attribute__((section("fmod_ret/__x64_sys_rseq"),used))
long rt_rseq_entry(unsigned long long *context)
{
 __sync_fetch_and_add(&rt_rseq_switch_observations.entered,1);
 if(rt_rseq_switch_hold.tid==(unsigned)task_id()){
  rt_rseq_switch_hold.first=RT_RSEQ_VARIANT;rt_rseq_switch_hold.entered=1;
  wait_loop(8388608,wait_return,(void *)0,0);
  if(!rt_rseq_switch_hold.stop)rt_rseq_switch_hold.timed_out=1;
  rt_rseq_switch_hold.last=RT_RSEQ_VARIANT;
 }
 long result=RT_RSEQ_SOURCE((const struct pt_regs *)context[0]);
 __sync_fetch_and_add(&rt_rseq_switch_observations.calls,1);
 if(result!=-38)__sync_fetch_and_add(&rt_rseq_switch_observations.bad,1);
 __sync_fetch_and_add(&rt_rseq_switch_observations.completed,1);
 return result;
}
char rt_rseq_license[] __attribute__((section("license"),used))="GPL";
