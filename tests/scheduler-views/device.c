// SPDX-License-Identifier: GPL-2.0-only
/* Diagnostic only: original class objects, real CPU stopper and rq lock. */
#include <linux/module.h>
#include <linux/capability.h>
#include <linux/ftrace.h>
#include <linux/miscdevice.h>
#include <linux/stop_machine.h>
#include <linux/uaccess.h>
#include "../sched/sched.h"
#include "control.h"
static const struct sched_class *classes[] = {
 &stop_sched_class, &dl_sched_class, &rt_sched_class, &fair_sched_class, &idle_sched_class,
};
static struct sched_class initial[5];
struct observation {struct rt_sched_observation result;unsigned int operation;};
static int inspect(void *argument)
{
 struct observation *request = argument;
 struct rt_sched_observation *result = &request->result;
 struct rq *rq = this_rq();struct rq_flags flags;
 unsigned int i;unsigned long entry;int displacement;
 void (*method)(struct rq *,struct task_struct *,int) = NULL;
 void (*update)(struct rq *) = NULL;
 result->task_is_stop = current->sched_class == &stop_sched_class;
 rq_lock(rq, &flags);
 if (request->operation == RT_SCHED_OBSERVE_UPDATE) update = READ_ONCE(current->sched_class->update_curr);
 else if (request->operation == RT_SCHED_OBSERVE_WAKEUP) method = READ_ONCE(current->sched_class->wakeup_preempt);
 else method = READ_ONCE(current->sched_class->task_tick);
 result->method = update ? (unsigned long)update : (unsigned long)method;
 entry = ftrace_location(result->method);
 if (!entry) {result->errors++;goto unlock;}
 memcpy(result->instruction, (void *)entry, sizeof(result->instruction));
 if (result->instruction[0] == 0xe9) {
  memcpy(&displacement, result->instruction + 1, sizeof(displacement));
  result->target = entry + 5 + displacement;
 }
 result->errors += result->target != result->expected_target;
 for (i = 0; i < 64; ++i) {
  if (update) update(rq);else method(rq, current, 0);
  ++result->calls;
 }
unlock:
 rq_unlock(rq, &flags);
 result->order = result->tables_unchanged = 1;
 for (i = 0; i < ARRAY_SIZE(classes); ++i) {
  result->classes[i] = (unsigned long)classes[i];
  result->tables_unchanged &= !memcmp(classes[i], &initial[i], sizeof(initial[i]));
  if (i) result->order &= sched_class_above(classes[i-1], classes[i]);
 }
 return 0;
}
static long control(struct file *file,unsigned int command,unsigned long argument)
{
 struct observation request = {.operation = command};int error;
 if (!capable(CAP_SYS_ADMIN)) return -EPERM;
 if (command != RT_SCHED_OBSERVE && command != RT_SCHED_OBSERVE_UPDATE && command != RT_SCHED_OBSERVE_WAKEUP) return -ENOTTY;
 if (copy_from_user(&request.result, (void __user *)argument, sizeof(request.result))) return -EFAULT;
 request.result.calls=request.result.errors=request.result.target=0;
 error=stop_one_cpu(cpumask_first(cpu_online_mask), inspect, &request);
 if (error) return error;
 return copy_to_user((void __user *)argument, &request.result, sizeof(request.result)) ? -EFAULT : 0;
}
static const struct file_operations operations = {.owner = THIS_MODULE, .unlocked_ioctl = control};
static struct miscdevice device = {.minor = MISC_DYNAMIC_MINOR, .name = "rt-sched-observe", .fops = &operations};
static int __init start(void)
{
 unsigned int i;
 for (i = 0; i < ARRAY_SIZE(classes); ++i) memcpy(&initial[i], READ_ONCE(classes[i]), sizeof(initial[i]));
 return misc_register(&device);
}
device_initcall(start);
