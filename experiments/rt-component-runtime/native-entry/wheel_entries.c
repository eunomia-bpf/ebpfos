/* SPDX-License-Identifier: GPL-2.0-only */
#include "wheel_samples.h"
struct observation {unsigned long long entered,completed,zero,nonzero,bad,held_entered,held_completed,first,last,work,busybox;};
static struct observation wheel __attribute__((section(".data.wheel")))={0};
static struct rt_wheel_samples wheel_samples __attribute__((section(".data.wheel_samples")))={0};
static long (*get_comm)(void *,unsigned)=(void *)16;
extern int calc_wheel_index(unsigned long,unsigned long,unsigned long *);
__attribute__((section("fentry/calc_wheel_index"),used)) long rt_wheel(unsigned long long *ctx)
{
 char comm[16]={0};get_comm(comm,16);if(__builtin_memcmp(comm,"busybox",8)==0)__sync_fetch_and_add(&wheel.busybox,1);
 __sync_fetch_and_add(&wheel.entered,1);
 int result=calc_wheel_index(ctx[0],ctx[1],(unsigned long *)ctx[2]);
 if(result)__sync_fetch_and_add(&wheel.nonzero,1);else __sync_fetch_and_add(&wheel.zero,1);
 __sync_fetch_and_add(&wheel.completed,1);return result;
}
/* Native oracle only: inspect the source output while its caller frame lives. */
__attribute__((section("fexit/calc_wheel_index"),used)) long rt_wheel_observe(unsigned long long *ctx)
{
 char comm[16]={0};get_comm(comm,16);if(__builtin_memcmp(comm,"busybox",8))return 0;
 unsigned long long i=__sync_fetch_and_add(&wheel_samples.seen,1);
 if(i<RT_WHEEL_SAMPLES){struct rt_wheel_sample *r=&wheel_samples.records[i];r->expires=ctx[0];r->clk=ctx[1];r->bucket=*(unsigned long *)ctx[2];r->result=(unsigned)ctx[3];__sync_fetch_and_add(&r->complete,1);}return 0;
}
/* Scalar/output replay, separately from published entry execution. */
__attribute__((section("syscall"),used)) int rt_wheel_replay(struct rt_wheel_sample *r)
{r->result=calc_wheel_index(r->expires,r->clk,(unsigned long *)&r->bucket);return 0;}
