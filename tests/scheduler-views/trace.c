// SPDX-License-Identifier: GPL-2.0-only
/* Diagnostic stock kprobes; no replacement-body modification or timing claim. */
#include <linux/module.h>
#include <linux/capability.h>
#include <linux/kprobes.h>
#include <linux/miscdevice.h>
#include <linux/uaccess.h>
#include "trace.h"
static char *methods[RT_SCHED_TRACE_METHODS];static unsigned int count;
module_param_array(methods, charp, &count, 0400);
static bool children;
module_param(children, bool, 0400);
struct observation {struct kprobe probe;atomic64_t calls[4];};
static struct observation observations[RT_SCHED_TRACE_METHODS];
static pid_t watched;
static int observe(struct kprobe *probe,struct pt_regs *registers)
{
 struct observation *item=container_of(probe,struct observation,probe);
 unsigned int cpu=raw_smp_processor_id();
 pid_t parent=0,owner=READ_ONCE(watched);
 if (children) {
  rcu_read_lock();parent=task_tgid_nr(rcu_dereference(current->real_parent));rcu_read_unlock();
 }
 if (owner && (task_tgid_nr(current)==owner || parent==owner) && cpu<4)
  atomic64_inc(&item->calls[cpu]);
 return 0;
}
static long control(struct file *file,unsigned int command,unsigned long argument)
{
 struct rt_sched_trace result={};unsigned int i,cpu;
 if (!capable(CAP_SYS_ADMIN)) return -EPERM;
 if (command==RT_SCHED_TRACE_START) {
  WRITE_ONCE(watched,0);
  for (i=0;i<count;++i) for (cpu=0;cpu<4;++cpu) atomic64_set(&observations[i].calls[cpu],0);
  WRITE_ONCE(watched,task_tgid_nr(current));return 0;
 }
 if (command!=RT_SCHED_TRACE_READ) return -ENOTTY;
 result.count=count;
 for (i=0;i<count;++i) {
  result.address[i]=(unsigned long)observations[i].probe.addr;
  for (cpu=0;cpu<4;++cpu) result.calls[i][cpu]=atomic64_read(&observations[i].calls[cpu]);
 }
 return copy_to_user((void __user *)argument,&result,sizeof(result))?-EFAULT:0;
}
static const struct file_operations operations={.owner=THIS_MODULE,.unlocked_ioctl=control,.llseek=noop_llseek};
static struct miscdevice device={.minor=MISC_DYNAMIC_MINOR,.name="rt-sched-trace",.fops=&operations,.mode=0600};
static int __init start(void)
{
 unsigned int i;int error;
 if (!count || count>RT_SCHED_TRACE_METHODS) return -EINVAL;
 for (i=0;i<count;++i) {
  observations[i].probe.symbol_name=methods[i];observations[i].probe.pre_handler=observe;
  error=register_kprobe(&observations[i].probe);if (error) goto undo;
 }
 error=misc_register(&device);if (!error) return 0;
undo:
 while (i) unregister_kprobe(&observations[--i].probe);
 return error;
}
static void __exit finish(void)
{
 unsigned int i;misc_deregister(&device);
 for (i=0;i<count;++i) unregister_kprobe(&observations[i].probe);
}
module_init(start);module_exit(finish);MODULE_LICENSE("GPL");
