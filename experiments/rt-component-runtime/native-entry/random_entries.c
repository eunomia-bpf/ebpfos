/* SPDX-License-Identifier: GPL-2.0-only */
#include "random_samples.h"
static struct rt_random_samples random_samples __attribute__((section(".data.random_samples")))={0};
static long (*get_comm)(void *,unsigned)=(void *)16;
static unsigned long long (*task_id)(void)=(void *)14;
static unsigned long long (*now)(void)=(void *)5;
extern unsigned long randomize_page(unsigned long,unsigned long);
static unsigned sample_begin(unsigned long long start,unsigned long long range)
{
 char comm[16]={0};get_comm(comm,16);if(__builtin_memcmp(comm,"busybox",8))return RT_RANDOM_SAMPLES;
 unsigned long long i=__sync_fetch_and_add(&random_samples.seen,1);
 if(i<RT_RANDOM_SAMPLES){struct rt_random_sample *r=&random_samples.records[i];r->task=task_id();r->start=start;r->range=range;r->begin=now();}
 return i<RT_RANDOM_SAMPLES?(unsigned)i:RT_RANDOM_SAMPLES;
}
static void sample_end(unsigned i,unsigned long long value)
{
 if(i<RT_RANDOM_SAMPLES){struct rt_random_sample *r=&random_samples.records[i];r->result=value;r->end=now();r->complete=1;}
}
/* Submit this actual entry for admission, without attaching on refusal. */
__attribute__((section("fentry/randomize_page"),used)) long rt_random(unsigned long long *ctx)
{return randomize_page(ctx[0],ctx[1]);}
/* Private execution control: this is not a replacement of Linux's entry. */
__attribute__((section("syscall"),used)) int rt_random_private(struct rt_random_request *r)
{
 unsigned i=sample_begin(r->start,r->range);unsigned long result=randomize_page(r->start,r->range);sample_end(i,result);return 0;
}
__attribute__((section("fentry/randomize_page"),used)) long rt_random_before(unsigned long long *ctx)
{sample_begin(ctx[0],ctx[1]);return 0;}
__attribute__((section("fexit/randomize_page"),used)) long rt_random_after(unsigned long long *ctx)
{
 unsigned long long task=task_id();
 for(unsigned i=0;i<RT_RANDOM_SAMPLES;++i){struct rt_random_sample *r=&random_samples.records[i];if(r->begin&&!r->complete&&r->task==task){sample_end(i,ctx[2]);break;}}
 return 0;
}
char random_license[] __attribute__((section("license"),used))="GPL";
