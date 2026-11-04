// SPDX-License-Identifier: GPL-2.0
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/hrtimer.h>
#include <linux/interrupt.h>
#include <linux/rcupdate.h>
#include <linux/uaccess.h>
#include <linux/mutex.h>
#include <linux/slab.h>
#include <linux/vmalloc.h>
#include <linux/mm.h>
#include "abi.h"
#define CREATE_TRACE_POINTS
#include "px3_trace.h"
static DEFINE_MUTEX(control_lock);
static struct hrtimer timer;
static struct px3_request *measurement;
static const void *addresses[PX3_CASES];
static unsigned phase, ticks;
static int done;
struct answer { u64 value; long status; };
static noinline struct answer native_load(const void *address)
{
 u64 value = PX3_INITIAL;
 long status = copy_from_kernel_nofault(&value, address, sizeof(value));
 return (struct answer){value, status};
}

static void measure(unsigned kind, unsigned index)
{
 struct px3_native_cell *cell = &measurement->cell[kind][phase][index];
 int depth = READ_ONCE(current->pagefault_disabled);
 int rcu = rcu_preempt_depth();
 unsigned pc = preempt_count();
 bool irq = irqs_disabled();
 struct answer answer;
 u64 expected = index >= 2 ? PX3_INITIAL : index == 0 ? 0xa5a5a5a5a5a5a5a5ULL : 0;
 if (!cell->calls) cell->depth_min = cell->depth_max = depth;
 if (depth < cell->depth_min) cell->depth_min = depth;
 if (depth > cell->depth_max) cell->depth_max = depth;
 cell->hard += in_hardirq() != 0; cell->irq_disabled += irq;
 cell->watching += rcu_is_watching();
 cell->atomic += in_atomic() != 0;
 cell->handler_disabled += faulthandler_disabled() != 0;
 answer = native_load(addresses[index]);
 cell->faults += answer.status != 0; cell->value = answer.value; cell->status = answer.status;
 /* Failed copy output is unspecified: validate status, then successful data. */
 cell->wrong_value += (!answer.status && answer.value != expected) ||
                      answer.status != (index >= 2 ? -EFAULT : 0);
 cell->load_context_changed += irq != irqs_disabled() || pc != preempt_count() ||
                               rcu != rcu_preempt_depth() ||
                               depth != READ_ONCE(current->pagefault_disabled);
 trace_px3_pf_scope_tp((unsigned long)addresses[index], index, kind, phase, depth);
 cell->entry_context_changed += irq != irqs_disabled() || pc != preempt_count() ||
                                rcu != rcu_preempt_depth() ||
                                depth != READ_ONCE(current->pagefault_disabled);
 cell->calls++;
}
static enum hrtimer_restart callback(struct hrtimer *unused)
{
 measure(1, ticks % PX3_CASES);
 if (++ticks == PX3_CASES * PX3_CALLS) {
  smp_store_release(&done, 1); return HRTIMER_NORESTART;
 }
 hrtimer_forward_now(&timer, ns_to_ktime(100000)); return HRTIMER_RESTART;
}
static long invoke(struct file *file, unsigned cmd, unsigned long arg)
{
 struct px3_request *r;
 unsigned char *page;
 unsigned i, j;
 long err = 0;
 if (cmd != PX3_RUN) return -EINVAL;
 r = kzalloc(sizeof(*r), GFP_KERNEL); if (!r) return -ENOMEM;
 mutex_lock(&control_lock);
 page = vmalloc(PAGE_SIZE);
 if (!page) { err = -ENOMEM; goto unlock; }
 memset(page, 0xa5, PAGE_SIZE); memset(page + 16, 0, 8);
 r->mapped = vmalloc_to_page(page) != NULL;
 r->guard_unmapped = vmalloc_to_page(page + PAGE_SIZE) == NULL;
 if (!r->mapped || !r->guard_unmapped) { err = -EINVAL; goto free_page; }
 addresses[0] = page; addresses[1] = page + 16;
 addresses[2] = page + PAGE_SIZE; addresses[3] = page + PAGE_SIZE - 4;
 measurement = r;
 r->entry_depth = READ_ONCE(current->pagefault_disabled);
 for (phase = 0; phase < PX3_PHASES; phase++) {
  u64 deadline;
  for (j = 0; j < phase; j++) pagefault_disable();
  rcu_read_lock();
  /* PREEMPT_RCU task scope: no explicit preemption disabling. */
  r->cpu = raw_smp_processor_id();
  for (i = 0; i < PX3_CASES * PX3_CALLS; i++) measure(0, i % PX3_CASES);
  rcu_read_unlock();
  for (j = 0; j < phase; j++) pagefault_enable();
  /* No task program is in flight when this timer starts. */
  for (j = 0; j < phase; j++) pagefault_disable();
  preempt_disable(); ticks = 0; WRITE_ONCE(done, 0);
  deadline = ktime_get_ns() + 2000000000ULL;
  hrtimer_start(&timer, ns_to_ktime(100000), HRTIMER_MODE_REL_PINNED_HARD);
  while (!smp_load_acquire(&done) && ktime_get_ns() < deadline) cpu_relax();
  r->timeout += !smp_load_acquire(&done);
  /* Cancel before dropping the count even on timeout. */
  hrtimer_cancel(&timer);
  preempt_enable();
  for (j = 0; j < phase; j++) pagefault_enable();
  if (r->timeout) break;
 }
 r->exit_depth = READ_ONCE(current->pagefault_disabled);
 measurement = NULL;
 if (copy_to_user((void __user *)arg, r, sizeof(*r))) err = -EFAULT;
free_page:
 vfree(page);
unlock:
 mutex_unlock(&control_lock); kfree(r); return err;
}
static const struct file_operations operations = {
 .owner = THIS_MODULE, .unlocked_ioctl = invoke,
};
static struct miscdevice device = {
 .minor = MISC_DYNAMIC_MINOR, .name = "px3-pf-scope", .fops = &operations,
};
static int __init start(void)
{
 hrtimer_setup(&timer, callback, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 return misc_register(&device);
}
static void __exit stop(void) { misc_deregister(&device); hrtimer_cancel(&timer); }
module_init(start); module_exit(stop); MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: nested nofault counts in task and hard timer contexts");
