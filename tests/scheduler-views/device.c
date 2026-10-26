// SPDX-License-Identifier: GPL-2.0-only
/* Diagnostic only: original class objects, real CPU stopper and rq lock. */
#include <linux/module.h>
#include <linux/capability.h>
#include <linux/ftrace.h>
#include <linux/jiffies.h>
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
static void identity(struct rt_sched_observation *result)
{
 unsigned int i;
 result->order = result->tables_unchanged = 1;
 for (i = 0; i < ARRAY_SIZE(classes); ++i) {
  result->classes[i] = (unsigned long)classes[i];
  result->tables_unchanged &= !memcmp(classes[i], &initial[i], sizeof(initial[i]));
  if (i) result->order &= sched_class_above(classes[i-1], classes[i]);
 }
}
static void entry_target(struct rt_sched_observation *result)
{
 unsigned long entry = ftrace_location(result->method);int displacement;
 if (!entry) {result->errors++;return;}
 memcpy(result->instruction, (void *)entry, sizeof(result->instruction));
 if (result->instruction[0] == 0xe9) {
  memcpy(&displacement, result->instruction + 1, sizeof(displacement));
  result->target = entry + 5 + displacement;
 }
 result->errors += result->target != result->expected_target;
}
static long interval(unsigned long argument)
{
 struct rt_sched_interval_observation request = {};
 struct rt_sched_observation *result=&request.binding;
 struct rq *rq;struct rq_flags flags;unsigned int i;
 unsigned int (*method)(struct rq *, struct task_struct *);
 if (copy_from_user(&request, (void __user *)argument, sizeof(request))) return -EFAULT;
 result->calls=result->errors=result->target=0;
 rq=task_rq_lock(current,&flags);
 method=READ_ONCE(current->sched_class->get_rr_interval);
 if (!method) {task_rq_unlock(rq,current,&flags);return -EOPNOTSUPP;}
 result->method=(unsigned long)method;result->task_is_stop=current->sched_class==&stop_sched_class;
 request.policy=current->policy;request.tick_nsec=TICK_NSEC;
 entry_target(result);
 for (i=0;i<64;++i) {
  unsigned int value=method(rq,current);
  if (!i) request.interval=value;else result->errors += value!=request.interval;
  ++result->calls;
 }
 task_rq_unlock(rq,current,&flags);identity(result);
 return copy_to_user((void __user *)argument,&request,sizeof(request))?-EFAULT:0;
}
static long priority(unsigned long argument)
{
 struct rt_sched_priority_observation request = {};
 struct rt_sched_observation *result=&request.binding;
 struct rq *rq;struct rq_flags flags;unsigned int i;
 u64 (*method)(struct rq *, struct task_struct *);
 if (copy_from_user(&request,(void __user *)argument,sizeof(request))) return -EFAULT;
 result->calls=result->errors=result->target=0;
 request.deadline_matches=request.accounting_valid=0;
 rq=task_rq_lock(current,&flags);
 if (current->sched_class!=&dl_sched_class) {task_rq_unlock(rq,current,&flags);return -EINVAL;}
 method=READ_ONCE(current->sched_class->get_prio);
 result->method=(unsigned long)method;result->task_is_stop=0;
 request.policy=current->policy;
 request.configured_runtime=current->dl.dl_runtime;
 request.configured_period=current->dl.dl_period;
 entry_target(result);update_rq_clock(rq);
 for (i=0;i<64;++i) {
  s64 remaining=current->dl.runtime;u64 accounted=current->se.sum_exec_runtime;
  request.returned_deadline=method(rq,current);
  request.deadline=current->dl.deadline;
  request.deadline_matches+=request.returned_deadline==request.deadline;
  request.accounting_valid+=current->dl.runtime<=remaining && current->se.sum_exec_runtime>=accounted;
  ++result->calls;
 }
 task_rq_unlock(rq,current,&flags);identity(result);
 return copy_to_user((void __user *)argument,&request,sizeof(request))?-EFAULT:0;
}
static long fair_update(unsigned long argument)
{
 struct rt_sched_fair_observation request = {};
 struct rt_sched_observation *result = &request.binding;
 struct rq *rq;struct rq_flags flags;struct sched_entity *entity;
 void (*method)(struct rq *);unsigned int i;
 if (copy_from_user(&request, (void __user *)argument, sizeof(request))) return -EFAULT;
 result->calls=result->errors=result->target=0;
 rq=task_rq_lock(current,&flags);
 if (current->sched_class!=&fair_sched_class) {task_rq_unlock(rq,current,&flags);return -EINVAL;}
 entity=&rq->donor->se;
 if (cfs_rq_of(entity)->curr!=entity) {task_rq_unlock(rq,current,&flags);return -EAGAIN;}
 method=READ_ONCE(current->sched_class->update_curr);
 result->method=(unsigned long)method;request.cpu=task_cpu(current);request.policy=current->policy;
 request.rq=(unsigned long)rq;request.entity=(unsigned long)entity;
 request.original_rq=rq==cpu_rq(request.cpu);entry_target(result);
 for (i=0;i<64;++i) {
  u64 before_start=entity->exec_start,before_sum=entity->sum_exec_runtime,now;
  s64 delta;
  update_rq_clock(rq);now=rq_clock_task(rq);delta=now-before_start;
  method(rq);
  request.accounting_valid+=delta>0 ? entity->exec_start==now && entity->sum_exec_runtime==before_sum+delta :
                                    entity->exec_start==before_start && entity->sum_exec_runtime==before_sum;
  ++result->calls;
 }
 request.exec_start=entity->exec_start;request.sum_exec_runtime=entity->sum_exec_runtime;
 task_rq_unlock(rq,current,&flags);identity(result);
 return copy_to_user((void __user *)argument,&request,sizeof(request))?-EFAULT:0;
}
static int inspect(void *argument)
{
 struct observation *request = argument;
 struct rt_sched_observation *result = &request->result;
 struct rq *rq = this_rq();struct rq_flags flags;
 unsigned int i;
 void (*method)(struct rq *,struct task_struct *,int) = NULL;
 void (*update)(struct rq *) = NULL;
 int (*select)(struct task_struct *, int, int) = NULL;
 int (*balance)(struct rq *, struct task_struct *, struct rq_flags *) = NULL;
 struct task_struct *(*pick)(struct rq *, struct rq_flags *) = NULL;
 void (*next)(struct rq *, struct task_struct *, bool) = NULL;
 result->task_is_stop = current->sched_class == &stop_sched_class;
 rq_lock(rq, &flags);
 if (request->operation == RT_SCHED_OBSERVE_SELECT) select = READ_ONCE(current->sched_class->select_task_rq);
 else if (request->operation == RT_SCHED_OBSERVE_BALANCE) balance = READ_ONCE(current->sched_class->balance);
 else if (request->operation == RT_SCHED_OBSERVE_PICK) pick = READ_ONCE(current->sched_class->pick_task);
 else if (request->operation == RT_SCHED_OBSERVE_NEXT) next = READ_ONCE(current->sched_class->set_next_task);
 else if (request->operation == RT_SCHED_OBSERVE_UPDATE) update = READ_ONCE(current->sched_class->update_curr);
 else if (request->operation == RT_SCHED_OBSERVE_WAKEUP) method = READ_ONCE(current->sched_class->wakeup_preempt);
 else method = READ_ONCE(current->sched_class->task_tick);
 result->method = select ? (unsigned long)select : balance ? (unsigned long)balance :
  pick ? (unsigned long)pick : next ? (unsigned long)next : update ? (unsigned long)update : (unsigned long)method;
 entry_target(result);
 if (result->errors) goto unlock;
 for (i = 0; i < 64; ++i) {
  if (select) result->errors += select(current, task_cpu(current), 0) != task_cpu(current);
  else if (balance) result->errors += balance(rq, current, &flags) != sched_stop_runnable(rq);
  else if (pick) result->errors += pick(rq, &flags) != rq->stop;
  else if (next) {update_rq_clock(rq);next(rq, current, true);result->errors += current->se.exec_start != rq_clock_task(rq);}
  else if (update) update(rq);else method(rq, current, 0);
  ++result->calls;
 }
unlock:
 rq_unlock(rq, &flags);
 identity(result);
 return 0;
}
static long control(struct file *file,unsigned int command,unsigned long argument)
{
 struct observation request = {.operation = command};int error;
 if (!capable(CAP_SYS_ADMIN)) return -EPERM;
 if (command == RT_SCHED_INTERVAL) return interval(argument);
 if (command == RT_SCHED_PRIORITY) return priority(argument);
 if (command == RT_SCHED_FAIR_UPDATE) return fair_update(argument);
 if (command != RT_SCHED_OBSERVE && command != RT_SCHED_OBSERVE_UPDATE && command != RT_SCHED_OBSERVE_WAKEUP &&
     command != RT_SCHED_OBSERVE_SELECT && command != RT_SCHED_OBSERVE_BALANCE &&
     command != RT_SCHED_OBSERVE_PICK && command != RT_SCHED_OBSERVE_NEXT) return -ENOTTY;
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
