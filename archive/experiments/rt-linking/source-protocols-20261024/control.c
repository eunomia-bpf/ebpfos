// SPDX-License-Identifier: GPL-2.0-only
/* Native observation transport; publication stays in tools/rt.py object-link. */
#include <linux/capability.h>
#include <linux/file.h>
#include <linux/fs.h>
#include <linux/hrtimer.h>
#include <linux/interrupt.h>
#include <linux/kallsyms.h>
#include <linux/miscdevice.h>
#include <linux/module.h>
#include <linux/uaccess.h>
#include <linux/workqueue.h>
#include <linux/ebpfos_file_view.h>
#include "seek_control.h"
struct context_work { struct work_struct work;struct file *file;struct seek_context *out; };
static void seek_worker(struct work_struct *work)
{
 struct context_work *test=container_of(work,struct context_work,work);
 struct file *fresh;
 test->out->worker_mm=!!current->mm;
 test->out->worker_refs_before=file_count(test->file);
 test->out->worker_preempt_before=preempt_count();
 test->out->result=vfs_llseek(test->file,123,SEEK_SET);
 test->out->worker_refs_after=file_count(test->file);
 test->out->worker_preempt_after=preempt_count();
 test->out->position=test->file->f_pos;
 fresh=filp_open("/dev/zero",O_RDONLY,0);
 test->out->worker_new_result=IS_ERR(fresh)?PTR_ERR(fresh):vfs_llseek(fresh,123,SEEK_SET);
 if(!IS_ERR(fresh))filp_close(fresh,NULL);
 fput(test->file);
}
struct context_timer { struct hrtimer timer;struct file *file;loff_t (*global)(struct file *,loff_t,int);struct completion done;struct seek_context *out; };
static enum hrtimer_restart seek_irq(struct hrtimer *timer)
{
 struct context_timer *test=container_of(timer,struct context_timer,timer);
 test->out->irq_hard=!!in_hardirq();
 test->out->irq_refs_before=file_count(test->file);
 test->out->irq_preempt_before=preempt_count();
 test->out->irq_result=test->global(test->file,123,SEEK_SET);
 test->out->irq_refs_after=file_count(test->file);
 test->out->irq_preempt_after=preempt_count();
 complete(&test->done);return HRTIMER_NORESTART;
}
static long seek_control(struct file *file,unsigned cmd,unsigned long arg)
{
 struct seek_context out;
 struct context_work work;
 struct context_timer timer;
 if(!capable(CAP_SYS_ADMIN))return -EPERM;
 if(cmd==SEEK_CLEAR)return ebpfos_object_view_select(-1);
 if(cmd!=SEEK_CONTEXT)return -ENOTTY;
 if(copy_from_user(&out,(void __user *)arg,sizeof(out)))return -EFAULT;
 work.file=fget(out.descriptor);if(!work.file)return -EBADF;
 timer.file=get_file(work.file);
 work.out=&out;INIT_WORK(&work.work,seek_worker);
 queue_work(system_unbound_wq,&work.work);flush_work(&work.work);
 /* A hard interrupt calls the global entry on the same file state used
  * by the private object operation. It never consults task selection. */
 timer.global=(void *)kallsyms_lookup_name("null_lseek");
 if(!timer.global){fput(timer.file);return -ENOENT;}
 timer.out=&out;init_completion(&timer.done);
 hrtimer_setup(&timer.timer,seek_irq,CLOCK_MONOTONIC,HRTIMER_MODE_REL_HARD);
 hrtimer_start(&timer.timer,ns_to_ktime(100000),HRTIMER_MODE_REL_HARD);
 wait_for_completion(&timer.done);hrtimer_cancel(&timer.timer);fput(timer.file);
 return copy_to_user((void __user *)arg,&out,sizeof(out))?-EFAULT:0;
}
static const struct file_operations seek_ops={.owner=THIS_MODULE,.unlocked_ioctl=seek_control,.llseek=noop_llseek};
static struct miscdevice seek_device={.minor=MISC_DYNAMIC_MINOR,.name="seek-view-test",.fops=&seek_ops,.mode=0600};
static int __init seek_test_init(void){return misc_register(&seek_device);}
late_initcall(seek_test_init);
