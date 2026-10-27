// SPDX-License-Identifier: GPL-2.0-only
/* Diagnostic only: stock timekeeping reference and real task class methods. */
#include <linux/module.h>
#include <linux/capability.h>
#include <linux/completion.h>
#include <linux/ftrace.h>
#include <linux/jiffies.h>
#include <linux/kprobes.h>
#include <linux/miscdevice.h>
#include <linux/mutex.h>
#include <linux/timekeeping.h>
#include <linux/uaccess.h>
#include <linux/workqueue.h>
#include "../sched/sched.h"
#include "control.h"

extern const ktime_t *const __ebpfos_native_import_offsets[TK_OFFS_MAX];
extern int __ebpfos_native_import_sched_rr_timeslice;
static const struct sched_class *classes[5];
static typeof(&ftrace_location) locate;
static struct sched_class initial[5];
static DEFINE_MUTEX(serial);
static char *methods[4];
static unsigned int count, armed;
module_param_array(methods, charp, &count, 0400);
struct observed_probe {struct kprobe probe;atomic64_t calls;};
static struct observed_probe probes[4];
static struct task_struct *probe_task;
static ktime_t (*reference)(unsigned int *, ktime_t *, ktime_t *, ktime_t *);
static int rr_ms;
static int set_interval(const char *text, const struct kernel_param *parameter)
{
 int value, error=kstrtoint(text,0,&value);
 if(error)return error;
 if(value<1||value>10000)return -EINVAL;
 WRITE_ONCE(__ebpfos_native_import_sched_rr_timeslice,msecs_to_jiffies(value));
 *(int *)parameter->arg=value;
 return 0;
}
static const struct kernel_param_ops interval_parameter={.set=set_interval,.get=param_get_int};
module_param_cb(rr_ms,&interval_parameter,&rr_ms,0600);
static int hit(struct kprobe *probe, struct pt_regs *registers)
{
 if(READ_ONCE(probe_task)==current)
  atomic64_inc(&container_of(probe,struct observed_probe,probe)->calls);
 return 0;
}
static void disarm(void)
{
 while(armed)unregister_kprobe(&probes[--armed].probe);
}
static unsigned long target(unsigned long method, unsigned int *errors)
{
 unsigned long entry=locate(method);int displacement;
 if(!entry){++*errors;return 0;}
 if(*(u8 *)entry!=0xe9)return 0;
 memcpy(&displacement,(void *)(entry+1),sizeof(displacement));
 return entry+5+displacement;
}
struct observation {
 struct work_struct work;struct completion done;
 struct task_struct *task;struct rt_time_observation result;
};
static void observe(struct work_struct *work)
{
 struct observation *job=container_of(work,struct observation,work);
 struct rt_time_observation *r=&job->result;
 struct rq *rq;struct rq_flags flags;unsigned long irq_flags;
 unsigned int sequence=~0U, i, j;u64 before[4];
 unsigned int (*interval)(struct rq *,struct task_struct *);
 r->has_mm=current->mm!=NULL;r->cpu=raw_smp_processor_id();
 r->clock_method=(unsigned long)ktime_mono_to_any;
 r->clock_target=target(r->clock_method,&r->errors);
 r->array=(unsigned long)__ebpfos_native_import_offsets;
 for(i=0;i<4;++i)before[i]=atomic64_read(&probes[i].calls);
 for(i=0;i<3;++i){r->expected[i]=S64_MIN;r->cells[i]=(unsigned long)__ebpfos_native_import_offsets[i];}
 /* The reference is the unchanged hrtimer reader, in its IRQ context. */
 local_irq_save(irq_flags);
 reference(&sequence,&r->expected[0],&r->expected[1],&r->expected[2]);
 local_irq_restore(irq_flags);
 for(i=0;i<3;++i)if(r->expected[i]==S64_MIN){++r->errors;goto finish;}
 for(i=0;i<64;++i)for(j=0;j<3;++j){
  ktime_t value;
  r->input=((s64)(i%3)-1)*123456789;
  WRITE_ONCE(probe_task,current);
  value=ktime_mono_to_any(r->input,j);
  WRITE_ONCE(probe_task,NULL);
  r->returned[j]=value;++r->time_calls;
  r->errors+=value!=r->input+r->expected[j];
  r->errors+=READ_ONCE(*__ebpfos_native_import_offsets[j])!=r->expected[j];
 }
 rq=task_rq_lock(job->task,&flags);
 r->policy=job->task->policy;
 interval=READ_ONCE(job->task->sched_class->get_rr_interval);
 r->interval_method=(unsigned long)interval;
 if(!interval||job->task->sched_class!=classes[2]){++r->errors;task_rq_unlock(rq,job->task,&flags);goto finish;}
 r->interval_target=target(r->interval_method,&r->errors);
 for(i=0;i<64;++i){
  unsigned int value;
  WRITE_ONCE(probe_task,current);
  value=interval(rq,job->task);
  WRITE_ONCE(probe_task,NULL);
  if(!i)r->interval=value;else r->errors+=value!=r->interval;
  ++r->interval_calls;
 }
 task_rq_unlock(rq,job->task,&flags);
 r->tick_nsec=TICK_NSEC;r->order=r->tables_unchanged=1;
 for(i=0;i<5;++i){
  r->classes[i]=(unsigned long)classes[i];
  r->tables_unchanged&=!memcmp(classes[i],&initial[i],sizeof(initial[i]));
  if(i)r->order&=sched_class_above(classes[i-1],classes[i]);
 }
finish:
 WRITE_ONCE(probe_task,NULL);
 for(i=0;i<4;++i)r->probes[i]=atomic64_read(&probes[i].calls)-before[i];
 complete(&job->done);
}
static long control(struct file *file,unsigned int command,unsigned long argument)
{
 struct observation job={};long error=0;
 if(!capable(CAP_SYS_ADMIN))return -EPERM;
 if(command!=RT_TIME_OBSERVE&&command!=RT_TIME_DISARM)return -EINVAL;
 mutex_lock(&serial);
 if(command==RT_TIME_DISARM){disarm();goto finish;}
 if(copy_from_user(&job.result,(void __user *)argument,sizeof(job.result))){error=-EFAULT;goto finish;}
 if(job.result.cpu>=nr_cpu_ids||!cpu_online(job.result.cpu)){error=-EINVAL;goto finish;}
 job.task=current;get_task_struct(job.task);init_completion(&job.done);INIT_WORK(&job.work,observe);
 queue_work_on(job.result.cpu,system_wq,&job.work);wait_for_completion(&job.done);put_task_struct(job.task);
 if(copy_to_user((void __user *)argument,&job.result,sizeof(job.result)))error=-EFAULT;
finish:
 mutex_unlock(&serial);return error;
}
static const struct file_operations operations={.owner=THIS_MODULE,.unlocked_ioctl=control,.llseek=noop_llseek};
static struct miscdevice device={.minor=MISC_DYNAMIC_MINOR,.name="rt-time-observe",.fops=&operations,.mode=0600};
static int __init start(void)
{
 struct kprobe resolver={.symbol_name="kallsyms_lookup_name"};
 static const char *const names[]={"stop_sched_class","dl_sched_class","rt_sched_class","fair_sched_class","idle_sched_class"};
 unsigned long (*lookup)(const char *);int error;unsigned int i;
 error=register_kprobe(&resolver);if(error)return error;
 lookup=(void *)resolver.addr;unregister_kprobe(&resolver);
 reference=(void *)lookup("ktime_get_update_offsets_now");if(!reference)return -ENOENT;
 locate=(void *)lookup("ftrace_location");if(!locate)return -ENOENT;
 for(i=0;i<5;++i){
  classes[i]=(void *)lookup(names[i]);if(!classes[i])return -ENOENT;
  memcpy(&initial[i],classes[i],sizeof(initial[i]));
 }
 if(count&&count!=4)return -EINVAL;
 for(i=0;i<count;++i){
  probes[i].probe.symbol_name=methods[i];probes[i].probe.pre_handler=hit;
  error=register_kprobe(&probes[i].probe);if(error)goto undo;++armed;
 }
 error=misc_register(&device);if(!error)return 0;
undo:
 disarm();return error;
}
static void __exit finish(void){misc_deregister(&device);disarm();}
module_init(start);module_exit(finish);MODULE_LICENSE("GPL");
