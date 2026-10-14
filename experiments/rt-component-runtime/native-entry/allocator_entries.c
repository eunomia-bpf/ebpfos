/* SPDX-License-Identifier: GPL-2.0-only */
#include "allocator_types.h"
#include "allocator_samples.h"
#ifndef RT_VERSION
#define RT_VERSION 1
#endif
struct observation {unsigned long long entered,completed,zero,nonzero,bad,held_entered,held_completed,first,last,work,busybox;};
static struct observation allocator __attribute__((section(".data.allocator")))={0};
static struct rt_allocator_samples samples __attribute__((section(".data.allocator_samples")))={0};
static const volatile unsigned long long allocator_tids[8] __attribute__((section(".data.allocator_setting")))={0};
static unsigned held_bits __attribute__((section(".data.allocator_held")))=0;
static long (*get_comm)(void *,unsigned)=(void *)16;
static unsigned long long (*task_id)(void)=(void *)14;
static long (*loop)(unsigned,long (*)(unsigned,void *),void *,unsigned long long)=(void *)181;
extern void pcpu_block_update(struct pcpu_block_md *,int,int);
static long delay(unsigned index,void *unused)
{(void)index;(void)unused;for(unsigned i=0;i<16;++i)__sync_fetch_and_add(&allocator.work,1);return 0;}
__attribute__((section("fentry/pcpu_block_update"),used)) long rt_allocator(unsigned long long *ctx)
{
 char comm[16]={0};get_comm(comm,16);if(!__builtin_memcmp(comm,"busybox",8))__sync_fetch_and_add(&allocator.busybox,1);
 __sync_fetch_and_add(&allocator.entered,1);unsigned tid=(unsigned)task_id();int held=0;
 for(unsigned i=0;i<8;++i)if(allocator_tids[i]==tid){unsigned bit=1U<<i;held=!(__sync_fetch_and_or(&held_bits,bit)&bit);break;}
 if(held){allocator.first=RT_VERSION;__sync_fetch_and_add(&allocator.held_entered,1);loop(1048576,delay,(void *)0,0);}
 pcpu_block_update((struct pcpu_block_md *)ctx[0],(int)ctx[1],(int)ctx[2]);
 if(held){allocator.last=RT_VERSION;__sync_fetch_and_add(&allocator.held_completed,1);}
 __sync_fetch_and_add(&allocator.zero,1);__sync_fetch_and_add(&allocator.completed,1);return 0;
}
/* Separate native-only entry/return observers record actual Linux state.
 * The selected source is a leaf; same-task calls cannot nest within it. */
__attribute__((section("fentry/pcpu_block_update"),used)) long rt_allocator_before(unsigned long long *ctx)
{
 char comm[16]={0};get_comm(comm,16);if(__builtin_memcmp(comm,"busybox",8))return 0;
 unsigned long long i=__sync_fetch_and_add(&samples.seen,1);
 if(i<RT_ALLOCATOR_SAMPLES){struct rt_allocator_sample *r=&samples.records[i];
  __builtin_memcpy(r->before,(void *)ctx[0],32);r->start=(int)ctx[1];r->end=(int)ctx[2];r->tid=task_id();__sync_fetch_and_add(&r->entered,1);}
 return 0;
}
__attribute__((section("fexit/pcpu_block_update"),used)) long rt_allocator_after(unsigned long long *ctx)
{
 char comm[16]={0};get_comm(comm,16);if(__builtin_memcmp(comm,"busybox",8))return 0;
 unsigned long long tid=task_id();
 for(unsigned i=0;i<RT_ALLOCATOR_SAMPLES;++i){struct rt_allocator_sample *r=&samples.records[i];
  if(r->entered && !r->complete && r->tid==tid){__builtin_memcpy(r->after,(void *)ctx[0],32);__sync_fetch_and_add(&r->complete,1);break;}}
 return 0;
}
__attribute__((section("syscall"),used)) int rt_allocator_replay(struct rt_allocator_sample *r)
{struct pcpu_block_md value;__builtin_memcpy(&value,r->before,32);pcpu_block_update(&value,r->start,r->end);__builtin_memcpy(r->after,&value,32);return 0;}
char allocator_license[] __attribute__((section("license"),used))="GPL";
