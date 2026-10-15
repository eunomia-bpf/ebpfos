/* SPDX-License-Identifier: GPL-2.0-only */
#include "random_link_data.h"
#include "random_samples.h"
struct random_link_observation random_link __attribute__((section(".data.random_link")))={0};
const volatile unsigned long long random_link_tids[8] __attribute__((section(".data.random_link_setting")))={0};
const volatile unsigned long long random_link_signal_masks[8] __attribute__((section(".data.random_link_signals")))={0};
volatile struct random_link_release random_link_release_trace[8] __attribute__((section(".data.random_link_trace")))={0};
static struct rt_random_samples random_samples __attribute__((section(".data.random_samples")))={0};
static long (*get_comm)(void *,unsigned)=(void *)16;
static unsigned long long (*task_id)(void)=(void *)14;
static unsigned long long (*now)(void)=(void *)5;
extern unsigned long randomize_page(unsigned long,unsigned long);
static unsigned begin(unsigned long long start,unsigned long long range)
{
 char comm[16]={0};get_comm(comm,16);if(__builtin_memcmp(comm,"busybox",8))return RT_RANDOM_SAMPLES;
 unsigned long long i=__sync_fetch_and_add(&random_samples.seen,1);
 if(i<RT_RANDOM_SAMPLES){struct rt_random_sample *r=&random_samples.records[i];r->task=task_id();r->start=start;r->range=range;r->begin=now();}
 return i<RT_RANDOM_SAMPLES?(unsigned)i:RT_RANDOM_SAMPLES;
}
static void end(unsigned i,unsigned long long value)
{if(i<RT_RANDOM_SAMPLES){struct rt_random_sample *r=&random_samples.records[i];r->result=value;r->end=now();r->complete=1;}}
static void count(unsigned long value)
{
 char comm[16]={0};get_comm(comm,16);if(!__builtin_memcmp(comm,"busybox",8))__sync_fetch_and_add(&random_link.busybox,1);
 if(value)__sync_fetch_and_add(&random_link.nonzero,1);else __sync_fetch_and_add(&random_link.zero,1);
 __sync_fetch_and_add(&random_link.completed,1);
}
__attribute__((section("fentry/randomize_page"),used)) unsigned long rt_random_link(unsigned long long *ctx)
{
 __sync_fetch_and_add(&random_link.entered,1);int held=rt_random_link_hold();unsigned i=begin(ctx[0],ctx[1]);
 unsigned long value=randomize_page(ctx[0],ctx[1]);end(i,value);
 if(held){random_link.last=RT_VERSION;__sync_fetch_and_add(&random_link.held_completed,1);}
 count(value);return value;
}
/* Read-only observations around the separately running original Linux body. */
__attribute__((section("fentry/randomize_page"),used)) long rt_random_link_before(unsigned long long *ctx)
{__sync_fetch_and_add(&random_link.entered,1);begin(ctx[0],ctx[1]);return 0;}
__attribute__((section("fexit/randomize_page"),used)) long rt_random_link_observe(unsigned long long *ctx)
{
 unsigned long long task=task_id();
 for(unsigned i=0;i<RT_RANDOM_SAMPLES;++i){struct rt_random_sample *r=&random_samples.records[i];if(r->begin&&!r->complete&&r->task==task){end(i,ctx[2]);break;}}
 count(ctx[2]);return 0;
}
char random_link_license[] __attribute__((section("license"),used))="GPL";
