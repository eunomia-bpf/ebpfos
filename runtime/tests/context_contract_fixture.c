// SPDX-License-Identifier: GPL-2.0-only OR MIT
/* Diagnostic original owner. Its Linux calls already provide exclusion,
 * lifetime and context; link checks add no instruction to these paths. */
#include <linux/module.h>
#include <linux/bpf.h>
#include <linux/btf.h>
#include <linux/btf_ids.h>
#include <linux/completion.h>
#include <linux/delay.h>
#include <linux/file.h>
#include <linux/fs.h>
#include <linux/hrtimer.h>
#include <linux/interrupt.h>
#include <linux/miscdevice.h>
#include <linux/mutex.h>
#include <linux/rcupdate.h>
#include <linux/spinlock.h>
#include <linux/timer.h>
#include <linux/uaccess.h>
#include "context_contract_fixture.h"
unsigned long f8_task(unsigned long);
unsigned long f8_softirq(unsigned long);
unsigned long f8_hardirq(unsigned long);
unsigned long f8_native_probe(void);
unsigned long f8_native_drop(void);
unsigned long f8_native_rcu_exit(void);
unsigned long f8_native_rcu_enter(void);
static DEFINE_MUTEX(owner_mutex);
static DEFINE_SPINLOCK(guard);
static struct file *owner_file;
static atomic64_t probes=ATOMIC64_INIT(0);
static struct f8_run observed;
static struct completion soft_done,hard_done;
static struct timer_list soft_timer;
static struct hrtimer hard_timer;
__bpf_kfunc_start_defs();
__bpf_kfunc unsigned long f8_native_probe(void)
{
 /* A hard IRQ can interrupt a serving softirq. Record the innermost level. */
 unsigned long result=1UL << interrupt_context_level();
 if(irqs_disabled())result|=F8_IRQ_OFF;
 if(spin_is_locked(&guard))result|=F8_LOCKED;
 if(rcu_read_lock_held())result|=F8_RCU;
 if(file_count(owner_file)>0)result|=F8_LIVE_REF;
 atomic64_inc(&probes);return result;
}
/* These are real implicit Native resource effects. Unsafe BPF versions that
 * call them are loaded, then refused by the context checker and never run. */
__bpf_kfunc unsigned long f8_native_drop(void) { fput(owner_file);return 0; }
__bpf_kfunc unsigned long f8_native_rcu_exit(void) { rcu_read_unlock();return 0; }
__bpf_kfunc unsigned long f8_native_rcu_enter(void) { rcu_read_lock();return 0; }
__bpf_kfunc_end_defs();
BTF_KFUNCS_START(f8_kfuncs)
BTF_ID_FLAGS(func,f8_native_probe)
BTF_ID_FLAGS(func,f8_native_drop)
BTF_ID_FLAGS(func,f8_native_rcu_exit)
BTF_ID_FLAGS(func,f8_native_rcu_enter)
BTF_KFUNCS_END(f8_kfuncs)
static const struct btf_kfunc_id_set f8_set={.owner=THIS_MODULE,.set=&f8_kfuncs};
static void run_owner(unsigned int which)
{
 struct f8_sample *sample=&observed.samples[which];unsigned long flags;
 /* Only task context reaches this original sleeping call. The link-time
  * certificate records it as an opaque Native sleeping operation. */
 if(which==0)msleep(1);
 sample->irq_before=irqs_disabled();sample->references_before=file_count(owner_file);
 get_file(owner_file);
 spin_lock_irqsave(&guard,flags);rcu_read_lock();
 if(which==0)sample->value=f8_task(F8_NONCE);
 else if(which==1)sample->value=f8_softirq(F8_NONCE);
 else sample->value=f8_hardirq(F8_NONCE);
 rcu_read_unlock();spin_unlock_irqrestore(&guard,flags);
 fput(owner_file);
 sample->references_after=file_count(owner_file);sample->irq_after=irqs_disabled();
}
static void soft_fn(struct timer_list *timer) { run_owner(1);complete(&soft_done); }
static enum hrtimer_restart hard_fn(struct hrtimer *timer)
{ run_owner(2);complete(&hard_done);return HRTIMER_NORESTART; }
static long control(struct file *file,unsigned int command,unsigned long argument)
{
 if(command!=F8_RUN)return -ENOTTY;
 mutex_lock(&owner_mutex);owner_file=get_file(file);memset(&observed,0,sizeof(observed));
 observed.native_before=atomic64_read(&probes);
 run_owner(0);
 reinit_completion(&soft_done);mod_timer(&soft_timer,jiffies+1);wait_for_completion(&soft_done);
 reinit_completion(&hard_done);hrtimer_start(&hard_timer,ns_to_ktime(1000000),HRTIMER_MODE_REL_HARD);
 wait_for_completion(&hard_done);
 observed.native_after=atomic64_read(&probes);
 int error=copy_to_user((void __user *)argument,&observed,sizeof(observed))?-EFAULT:0;
 fput(owner_file);owner_file=NULL;mutex_unlock(&owner_mutex);return error;
}
static const struct file_operations controls={.owner=THIS_MODULE,.unlocked_ioctl=control};
static struct miscdevice device={.minor=MISC_DYNAMIC_MINOR,.name="f8-context",.fops=&controls};
static int __init start(void)
{
 int error=register_btf_kfunc_id_set(BPF_PROG_TYPE_TRACING,&f8_set);if(error)return error;
 init_completion(&soft_done);init_completion(&hard_done);
 timer_setup(&soft_timer,soft_fn,0);
 hrtimer_setup(&hard_timer,hard_fn,CLOCK_MONOTONIC,HRTIMER_MODE_REL_HARD);
 return misc_register(&device);
}
static void __exit finish(void)
{ misc_deregister(&device);timer_delete_sync(&soft_timer);hrtimer_cancel(&hard_timer); }
module_init(start);module_exit(finish);MODULE_LICENSE("GPL");
