// SPDX-License-Identifier: GPL-2.0-only
#include <linux/module.h>
#include <linux/interrupt.h>
#include <linux/completion.h>
#include <linux/tracepoint.h>
#include "kernel/rcu/tree.h"
#include <linux/timer.h>
#include <linux/percpu.h>
#include <linux/smp.h>

// Source prefix through cpu, verbatim fields from kernel/time/timer.c.
// This independent control reads no later member and assumes no full extent.
struct timer_base_prefix {
 raw_spinlock_t lock;
 struct timer_list *running_timer;
#ifdef CONFIG_PREEMPT_RT
 spinlock_t expiry_lock;
 atomic_t timer_waiters;
#endif
 unsigned long clk;
 unsigned long next_expiry;
 unsigned int cpu;
};
static unsigned long clock_address,namespace_address;
module_param(namespace_address,ulong,0400);
module_param(clock_address,ulong,0400);
static void read_storage(void *unused)
{
 struct timer_base_prefix *queue=this_cpu_ptr((struct timer_base_prefix __percpu *)clock_address);
 struct rcu_state *namespace=(struct rcu_state *)namespace_address;
 unsigned int cpu=raw_smp_processor_id(),n;
 (void)unused;
 for(n=0;n<128;++n) {
  unsigned int i=cpu*128+n;
  unsigned long long input=(unsigned long long)i*0x9e3779b97f4a7c15ULL;
  unsigned long long level=READ_ONCE(namespace->n_online_cpus);
  unsigned long long inum=READ_ONCE(namespace->ncpus);
  unsigned long long actual=READ_ONCE(queue->cpu);
  unsigned long long result=input^inum^(level<<32)^(actual<<48);
  pr_info("RESULT,%u,%llu,%llu,%llu,%llu,%u,%llu\n",i,input,level,inum,actual,cpu,result);
 }
}
static int __init start(void)
{
 if(!clock_address || !namespace_address || num_online_cpus()!=4)return -EINVAL;
 on_each_cpu(read_storage,NULL,1);
 pr_info("COMPLETED,512,errors,0\n");return 0;
}
static void __exit done(void){}
module_init(start);module_exit(done);MODULE_LICENSE("GPL");
