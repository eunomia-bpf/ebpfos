// SPDX-License-Identifier: GPL-2.0
#include <linux/module.h>
#include <linux/percpu.h>
#include <linux/cpu.h>
#include <linux/sched.h>
#include <linux/slab.h>
#include <linux/ktime.h>
static DEFINE_PER_CPU(u64,cpu_value);
static int __init start(void){
 struct cpumask *saved;unsigned source,dest,round,cpu,bad=0;u64 begin,elapsed;
 if(num_online_cpus()<4)return -EINVAL;
 saved=kmalloc(cpumask_size(),GFP_KERNEL);if(!saved)return -ENOMEM;
 cpumask_copy(saved,current->cpus_ptr);begin=ktime_get_ns();
 for(round=0;round<64;++round){
  u64 *retained,*live,old_value,current_value;int err;
  for_each_online_cpu(cpu)per_cpu(cpu_value,cpu)=100+cpu;
  source=round%4;dest=(source+1)%4;
  err=set_cpus_allowed_ptr(current,cpumask_of(source));if(err){bad++;break;}
  preempt_disable();retained=this_cpu_ptr(&cpu_value);old_value=*retained;cpu=smp_processor_id();preempt_enable();
  if(cpu!=source||old_value!=100+source)++bad;
  // Deliberate scheduling boundary: the storage still exists, but the token
  // "belongs to the executing CPU" no longer holds for retained.
  err=set_cpus_allowed_ptr(current,cpumask_of(dest));if(err){bad++;break;}
  preempt_disable();live=this_cpu_ptr(&cpu_value);current_value=*live;cpu=smp_processor_id();
  if(cpu!=dest||current_value!=100+dest||retained==live||*retained!=100+source)++bad;
  *retained=1000+round;
  if(per_cpu(cpu_value,source)!=1000+round||*live!=100+dest)++bad;
  preempt_enable();
  if(round<8)pr_info("PX3_CPU_POINTER round=%u from=%u to=%u retained_before=%llu live=%llu retained_after=%llu\n",round,source,dest,old_value,current_value,*retained);
 }
 elapsed=ktime_get_ns()-begin;
 if(set_cpus_allowed_ptr(current,saved))++bad;
 kfree(saved);
 pr_info("PX3_MIGRATION_DONE transitions=%u cpus=%u mismatches=%u elapsed_ns=%llu\n",round,num_online_cpus(),bad,elapsed);return bad?-EINVAL:0;
}
static void __exit stop(void){}
module_init(start);module_exit(stop);MODULE_LICENSE("GPL");MODULE_DESCRIPTION("Native per-CPU pointer migration prototype");
