// SPDX-License-Identifier: GPL-2.0-only
// Calls original Linux functions in a separate native guest. Never a BPF kfunc.
#include <linux/module.h>
#include <linux/sched.h>
#include <linux/sched/cputime.h>
#include <linux/ptrace.h>
#include <linux/swait.h>
#include <linux/srcutree.h>
#include <linux/interrupt.h>
#include <linux/tracepoint.h>
#include "kernel/rcu/tree.h"
static unsigned long ptrace_address,cputime_address,swake_address,usage_address;
module_param(ptrace_address,ulong,0400);module_param(cputime_address,ulong,0400);
module_param(swake_address,ulong,0400);module_param(usage_address,ulong,0400);
static int __init start(void) {
 bool (*trace)(struct task_struct *,unsigned int)=(void *)ptrace_address;
 void (*adjust)(struct task_cputime *,struct prev_cputime *,u64 *,u64 *)=(void *)cputime_address;
 void (*wake)(struct swait_queue_head *)=(void *)swake_address;
 struct swait_queue_head *q=&((struct rcu_state *)usage_address)->expedited_wq;
 unsigned n;if(!trace||!adjust||!wake||!usage_address)return -EINVAL;
 for(n=0;n<256;++n) {
  unsigned mode=17|((n&1)<<1);u64 u,s,bu,bs;struct task_cputime input={.utime=n,.stime=n*13,.sum_exec_runtime=0};
  bool allowed=trace(&init_task,mode);
  pr_info("RESULT,ptrace_may_access,%u,%u,%u,0,0,0,0,0,0,0\n",n,allowed,mode);
  bu=init_task.prev_cputime.utime;bs=init_task.prev_cputime.stime;
  adjust(&input,&init_task.prev_cputime,&u,&s);
  pr_info("RESULT,cputime_adjust,%u,%llu,%llu,%llu,%llu,0,0,0,0,0\n",n,
    init_task.prev_cputime.utime-bu,init_task.prev_cputime.stime-bs,u-bu,s-bs);
  if(!list_empty(&q->task_list))return -EBUSY;
  wake(q);
  pr_info("RESULT,swake_up_one,%u,%u,%u,0,0,0,0,0,0,0\n",n,q->task_list.next==&q->task_list,q->task_list.prev==&q->task_list);
 }
 pr_info("COMPLETED,native,768\n");return 0;
}
static void __exit stop(void){}
module_init(start);module_exit(stop);MODULE_LICENSE("GPL");
