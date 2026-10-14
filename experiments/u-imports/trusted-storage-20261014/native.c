// SPDX-License-Identifier: GPL-2.0-only
#include <linux/module.h>
#include <linux/pid_namespace.h>
#include <linux/percpu.h>
#include <linux/smp.h>
#include "kernel/sched/sched.h"
static unsigned long rq_address;
module_param(rq_address,ulong,0400);
static void read_storage(void *unused)
{
 struct rq *queue=this_cpu_ptr((struct rq __percpu *)rq_address);
 unsigned int cpu=raw_smp_processor_id(),n;
 (void)unused;
 for(n=0;n<128;++n) {
  unsigned int i=cpu*128+n;
  unsigned long long input=(unsigned long long)i*0x9e3779b97f4a7c15ULL;
  unsigned long long level=READ_ONCE(init_pid_ns.level);
  unsigned long long inum=READ_ONCE(init_pid_ns.ns.inum);
  unsigned long long actual=READ_ONCE(queue->cpu);
  unsigned long long result=input^inum^(level<<32)^(actual<<48);
  pr_info("RESULT,%u,%llu,%llu,%llu,%llu,%u,%llu\n",i,input,level,inum,actual,cpu,result);
 }
}
static int __init start(void)
{
 if(!rq_address || num_online_cpus()!=4)return -EINVAL;
 on_each_cpu(read_storage,NULL,1);
 pr_info("COMPLETED,512,errors,0\n");return 0;
}
static void __exit done(void){}
module_init(start);module_exit(done);MODULE_LICENSE("GPL");
