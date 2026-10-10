// SPDX-License-Identifier: GPL-2.0
/* Test-only entry carrier. Native copying runs only in the native guest. */
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/hrtimer.h>
#include <linux/interrupt.h>
#include <linux/rcupdate.h>
#include <linux/uaccess.h>
#include <linux/mutex.h>
#include "abi.h"
#define CREATE_TRACE_POINTS
#include "px3_trace.h"
static DEFINE_MUTEX(lock);
static struct hrtimer timer;
static struct px3_request *measurement;
static struct task_struct *owner;
static int done;
static const u64 bytes[2] = {0xa7a6a5a4a3a2a1a0ULL, 0xafaeadacabaaa9a8ULL};
static void measure(void)
{
 struct px3_request *r = measurement;
 bool irq = irqs_disabled();
 r->cpu = smp_processor_id(); r->irq_disabled = irq;
 r->interrupt = in_interrupt() != 0; r->hard = in_hardirq() != 0;
 r->has_mm = current->mm != NULL; r->same_task = current == owner;
 r->task = ((u64)task_tgid_vnr(current) << 32) | task_pid_vnr(current);
 r->preempt_before = preempt_count(); r->rcu_before = rcu_preempt_depth();
 r->pagefault_before = current->pagefault_disabled;
 if (r->compiled) trace_px3_user_store_context_tp(r->address);
 else r->status = copy_to_user_nofault((void __user *)(unsigned long)r->address, bytes, sizeof(bytes));
 r->preempt_after = preempt_count(); r->rcu_after = rcu_preempt_depth();
 r->pagefault_after = current->pagefault_disabled;
 r->changed_state = irq != irqs_disabled() || r->preempt_before != r->preempt_after ||
                    r->rcu_before != r->rcu_after || r->pagefault_before != r->pagefault_after;
 r->calls++;
}
static enum hrtimer_restart callback(struct hrtimer *unused)
{
 measure(); smp_store_release(&done, 1); return HRTIMER_NORESTART;
}
static long invoke(struct file *file, unsigned int cmd, unsigned long arg)
{
 struct px3_request request;
 unsigned long flags;
 u64 deadline;
 if (cmd != PX3_RUN) return -EINVAL;
 if (copy_from_user(&request, (void __user *)arg, sizeof(request))) return -EFAULT;
 if (request.kind > 2 || request.compiled > 1) return -EINVAL;
 request = (struct px3_request){.address = request.address, .kind = request.kind,
                               .compiled = request.compiled, .status = -2147483647-1};
 mutex_lock(&lock); measurement = &request; owner = current;
 // Hold the same task and mm on this CPU until the hard timer has finished.
 preempt_disable();
 if (request.kind == 0) measure();
 else if (request.kind == 1) { local_irq_save(flags); measure(); local_irq_restore(flags); }
 else {
  WRITE_ONCE(done, 0); deadline = ktime_get_ns() + 2000000000ULL;
  hrtimer_start(&timer, ns_to_ktime(50000), HRTIMER_MODE_REL_PINNED_HARD);
  while (!smp_load_acquire(&done) && ktime_get_ns() < deadline) cpu_relax();
  request.timeout = !smp_load_acquire(&done);
 }
 preempt_enable();
 if (request.kind == 2) hrtimer_cancel(&timer);
 measurement = NULL; owner = NULL;
 mutex_unlock(&lock);
 if (copy_to_user((void __user *)arg, &request, sizeof(request))) return -EFAULT;
 return 0;
}
static const struct file_operations operations = {.owner = THIS_MODULE, .unlocked_ioctl = invoke};
static struct miscdevice device = {.minor = MISC_DYNAMIC_MINOR, .name = "px3-user-store-context", .fops = &operations};
static int __init start(void)
{
 hrtimer_setup(&timer, callback, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 return misc_register(&device);
}
static void __exit stop(void) { misc_deregister(&device); hrtimer_cancel(&timer); }
module_init(start); module_exit(stop); MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: resident user stores across task and hard IRQ entries");
