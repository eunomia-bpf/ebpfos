// SPDX-License-Identifier: GPL-2.0-only
/* Read-only diagnosis using Linux's own unwind and task-locking routines.
 * The focused runner supplies the three unexported core addresses from its
 * non-randomized test image. This is a trusted diagnostic module, not admission.
 */
#include <linux/module.h>
#include <linux/proc_fs.h>
#include <linux/seq_file.h>
#include <linux/sched/signal.h>
#include <linux/stacktrace.h>
#include <linux/cpu.h>
#include <linux/smp.h>

struct observation {
 pid_t pid;
 char comm[TASK_COMM_LEN];
 int result, running, frames;
 unsigned long stack[64];
};
static struct observation tasks[1024];
static DEFINE_PER_CPU(struct observation, running);
static DEFINE_MUTEX(audit_lock);
static int (*const reliable)(struct task_struct *,unsigned long *,unsigned int)=
 (void *)RT_RELIABLE_TRACE_ADDR;
static int (*const call_task)(struct task_struct *,task_call_f,void *)=
 (void *)RT_TASK_CALL_ADDR;
static int (*const is_running)(const struct task_struct *)=(void *)RT_TASK_CURR_ADDR;
static void observe(struct task_struct *task,struct observation *row)
{
 row->pid=task->pid;memcpy(row->comm,task->comm,TASK_COMM_LEN);
 row->running=is_running(task);
 if (row->running && task!=current) {row->result=-EAGAIN;row->frames=0;return;}
 row->result=reliable(task,row->stack,ARRAY_SIZE(row->stack));
 row->frames=stack_trace_save_tsk(task,row->stack,ARRAY_SIZE(row->stack),0);
}
static int locked(struct task_struct *task,void *opaque)
{observe(task,opaque);return 0;}
static void current_cpu(void *unused)
{observe(current,this_cpu_ptr(&running));}
static void emit(struct seq_file *file,const char *phase,struct observation *row)
{
 int frame;
 seq_printf(file,"task,%s,%d,%s,%d,%d,%d\n",phase,row->pid,row->comm,row->running,row->result,row->frames);
 if (row->result<0)
  for(frame=0;frame<row->frames;++frame)
   seq_printf(file,"frame,%s,%d,%d,%pS\n",phase,row->pid,frame,(void *)row->stack[frame]);
}
static int show(struct seq_file *file,void *unused)
{
 struct task_struct *group,*task;
 unsigned int count=0,i;int cpu;
 mutex_lock(&audit_lock);cpus_read_lock();
 on_each_cpu(current_cpu,NULL,1);
 for_each_online_cpu(cpu)emit(file,"cpu",per_cpu_ptr(&running,cpu));
 rcu_read_lock();
 for_each_process_thread(group,task) {
  if(count==ARRAY_SIZE(tasks))break;
  call_task(task,locked,&tasks[count++]);
 }
 rcu_read_unlock();cpus_read_unlock();
 for(i=0;i<count;++i)emit(file,"task",&tasks[i]);
 mutex_unlock(&audit_lock);return 0;
}
static int start(void)
{return proc_create_single("rt_stack_audit",0400,NULL,show)?0:-ENOMEM;}
static void finish(void) {remove_proc_entry("rt_stack_audit",NULL);}
module_init(start);module_exit(finish);MODULE_LICENSE("GPL");
