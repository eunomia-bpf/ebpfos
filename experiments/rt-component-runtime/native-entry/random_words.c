/* SPDX-License-Identifier: GPL-2.0-only */
#include "random_samples.h"
static struct rt_random_words random_words __attribute__((section(".data.random_words")))={0};
static long (*get_comm)(void *,unsigned)=(void *)16;
static unsigned long long (*task_id)(void)=(void *)14;
static unsigned long long (*now)(void)=(void *)5;
/* This separate diagnostic owns its own map. It neither implements nor
 * replaces get_random_u64 and never supplies a value to the source. */
__attribute__((section("fexit/get_random_u64"),used)) long rt_random_word(unsigned long long *ctx)
{
 char comm[16]={0};get_comm(comm,16);if(__builtin_memcmp(comm,"busybox",8))return 0;
 unsigned long long i=__sync_fetch_and_add(&random_words.seen,1);
 if(i<RT_RANDOM_WORDS){struct rt_random_word *r=&random_words.records[i];r->task=task_id();r->value=ctx[0];r->time=now();}
 return 0;
}
char random_words_license[] __attribute__((section("license"),used))="GPL";
