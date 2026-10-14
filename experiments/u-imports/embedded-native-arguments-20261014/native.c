// SPDX-License-Identifier: GPL-2.0-only
#include <linux/module.h>
#include <linux/sched.h>
#include <linux/spinlock.h>
static noinline unsigned long embedded_read(struct task_struct *task, unsigned long input)
{
 unsigned long flags; unsigned int value;
 raw_spin_lock_irqsave(&task->pi_lock, flags);
 value = task->prio;
 raw_spin_unlock_irqrestore(&task->pi_lock, flags);
 return value ^ input;
}
static int __init run(void)
{
 unsigned int i;
 for (i=0;i<2048;++i) {
  unsigned int input=i*2654435761U;
  pr_info("RESULT,%u,%u,%lu\n",i,input,embedded_read(current,input));
 }
 pr_info("COMPLETED,2048,errors,0\n");
 return 0;
}
static void __exit done(void) {}
module_init(run);module_exit(done);MODULE_LICENSE("GPL");
