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
static void measure(unsigned kind, unsigned readable)
{
 struct px3_native_cell *cell = &measurement->cell[kind][phase][readable];
 unsigned length = measurement->length, i;
 unsigned char data[PX3_BUFFER];
 int depth = READ_ONCE(current->pagefault_disabled), rcu = rcu_preempt_depth();
 unsigned pc = preempt_count();
 bool irq = irqs_disabled();
 long status;
 unsigned prefix;
 memset(data, PX3_FILL, sizeof(data));
 cell->before = depth;
 cell->hard += in_hardirq() != 0; cell->irq_disabled += irq;
 status = copy_from_kernel_nofault(data, addresses[readable], length);
 cell->after = READ_ONCE(current->pagefault_disabled);
 cell->faults += status != 0; cell->status = status;
 cell->errors += status != (readable < length ? -EFAULT : 0);
 prefix = px3_prefix(length, readable);
 for (i = 0; i < PX3_BUFFER; i++) {
  /* Record every byte, but do not prescribe the failing load's output. */
  if (i < prefix) cell->errors += data[i] != 0x80 - readable + i;
  if (i >= length) cell->errors += data[i] != PX3_FILL;
  cell->data[i] = data[i];
 }
 cell->load_context_changed += irq != irqs_disabled() || pc != preempt_count() ||
                               rcu != rcu_preempt_depth() || depth != cell->after;
 trace_px3_copy_prefix_tp((unsigned long)addresses[readable], readable, kind, phase, depth);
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
 unsigned i, j, length;
 long err = 0;
 if (cmd != PX3_RUN) return -EINVAL;
 if (get_user(length, &((struct px3_request __user *)arg)->length)) return -EFAULT;
 if (length != 8 && length != 15 && length != 24) return -EINVAL;
 r = kzalloc(sizeof(*r), GFP_KERNEL); if (!r) return -ENOMEM;
 r->length = length;
 mutex_lock(&control_lock);
 page = vmalloc(PAGE_SIZE);
 if (!page) { err = -ENOMEM; goto unlock; }
 memset(page, 0, PAGE_SIZE);
 for (i = 0; i < 64; i++) page[PAGE_SIZE - 64 + i] = 0x40 + i;
 r->mapped = vmalloc_to_page(page) != NULL;
 r->guard_unmapped = vmalloc_to_page(page + PAGE_SIZE) == NULL;
 if (!r->mapped || !r->guard_unmapped) { err = -EINVAL; goto free_page; }
 for (i = 0; i < PX3_CASES; i++) addresses[i] = page + PAGE_SIZE - i;
 measurement = r;
 r->entry_depth = READ_ONCE(current->pagefault_disabled);
 for (phase = 0; phase < PX3_PHASES; phase++) {
  u64 deadline;
  for (j = 0; j < phase * 2; j++) pagefault_disable();
  rcu_read_lock();
  /* PREEMPT_RCU task scope: no explicit preemption disabling. */
  r->cpu = raw_smp_processor_id();
  for (i = 0; i < PX3_CASES * PX3_CALLS; i++) measure(0, i % PX3_CASES);
  rcu_read_unlock();
  for (j = 0; j < phase * 2; j++) pagefault_enable();
  /* No task program is in flight when this timer starts. */
  for (j = 0; j < phase * 2; j++) pagefault_disable();
  preempt_disable(); ticks = 0; WRITE_ONCE(done, 0);
  deadline = ktime_get_ns() + 2000000000ULL;
  hrtimer_start(&timer, ns_to_ktime(100000), HRTIMER_MODE_REL_PINNED_HARD);
  while (!smp_load_acquire(&done) && ktime_get_ns() < deadline) cpu_relax();
  r->timeout += !smp_load_acquire(&done);
  /* Cancel before dropping the count even on timeout. */
  hrtimer_cancel(&timer);
  preempt_enable();
  for (j = 0; j < phase * 2; j++) pagefault_enable();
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
 .minor = MISC_DYNAMIC_MINOR, .name = "px3-copy-prefix", .fops = &operations,
};
static int __init start(void)
{
 hrtimer_setup(&timer, callback, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 return misc_register(&device);
}
static void __exit stop(void) { misc_deregister(&device); hrtimer_cancel(&timer); }
module_init(start); module_exit(stop); MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: partial nofault copies across a kernel guard page");
