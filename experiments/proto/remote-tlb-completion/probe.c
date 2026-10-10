// SPDX-License-Identifier: GPL-2.0
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/uaccess.h>
#include <linux/mutex.h>
#include <linux/slab.h>
#include <linux/vmalloc.h>
#include <linux/mm.h>
#include <linux/smp.h>
#include <linux/kthread.h>
#include <linux/interrupt.h>
#include <linux/rcupdate.h>
#include <linux/ktime.h>
#include <asm/pgtable.h>
#include "abi.h"
struct fixture {
 struct page *a, *b;
 u64 *address, *direct_a, *direct_b;
 pte_t *ptep, original, target;
 call_single_data_t csd;
 struct px3_cell *cell;
 /* These flags carry protocol state, not the tested memory value. */
 int go, warm, early_probe, early_done, probe, ack, done, abort;
 unsigned cpu, phase;
};
static DEFINE_MUTEX(control_lock);
static void invalidate(void *data)
{
 struct fixture *f = data;
 asm volatile("invlpg (%0)" : : "r"(f->address) : "memory");
}
static void acknowledge(void *data)
{
 struct fixture *f = data;
 struct px3_cell *c = f->cell;
 unsigned pc = preempt_count();
 int depth = READ_ONCE(current->pagefault_disabled), rcu = rcu_preempt_depth();
 bool irq = irqs_disabled();
 c->callback_unlocked += !(READ_ONCE(f->csd.node.u_flags) & CSD_FLAG_LOCK);
 c->callback_pending += !smp_load_acquire(&f->ack);
 c->callback_hard += in_hardirq() != 0; c->callback_irq_disabled += irq;
 invalidate(f);
 /* Completion follows invalidation and the interrupted worker's stores. */
 asm volatile("mfence" : : : "memory");
 c->callback_context_changed += pc != preempt_count() || irq != irqs_disabled() ||
              depth != READ_ONCE(current->pagefault_disabled) || rcu != rcu_preempt_depth();
 c->callbacks++;
 smp_store_release(&f->ack, 1);
}
static bool await(struct fixture *f, int *flag)
{
 u64 deadline = ktime_get_mono_fast_ns() + NSEC_PER_SEC;
 unsigned spins = 0;
 while (!smp_load_acquire(flag)) {
  if (READ_ONCE(f->abort)) return false;
  cpu_relax();
  if (!(++spins & 1023) && ktime_get_mono_fast_ns() > deadline) {
   WRITE_ONCE(f->abort, 1); return false;
  }
 }
 return true;
}
/* A bounded inline spin keeps calls out of warm-to-access IRQ-off work.
 * Retention is still a measured outcome, never a required negative verdict. */
static __always_inline bool await_irqoff(struct fixture *f, int *flag)
{
 unsigned spins;
 for (spins = 0; spins < 100000000; spins++) {
  if (smp_load_acquire(flag)) return true;
  if (READ_ONCE(f->abort)) return false;
  cpu_relax();
 }
 WRITE_ONCE(f->abort, 1); return false;
}
static int worker(void *data)
{
 struct fixture *f = data;
 struct px3_cell *c = f->cell;
 unsigned round;
 for (round = 0; round < PX3_ROUNDS && !kthread_should_stop(); round++) {
  unsigned long flags;
  unsigned pc, j;
  int depth, rcu;
  while (!smp_load_acquire(&f->go)) {
   if (kthread_should_stop()) return 0;
   if (READ_ONCE(f->abort)) goto parked;
   schedule_timeout_uninterruptible(1);
  }
  for (j = 0; j < f->phase * 2; j++) pagefault_disable();
  preempt_disable(); local_irq_save(flags);
  pc = preempt_count(); depth = READ_ONCE(current->pagefault_disabled); rcu = rcu_preempt_depth();
  c->before = depth;
  c->warm = READ_ONCE(*f->address); WRITE_ONCE(*f->address, c->warm);
  c->warm_errors += c->warm != PX3_A;
  smp_store_release(&f->warm, 1);
  if (!await_irqoff(f, &f->early_probe)) {
   c->timeouts++; local_irq_restore(flags); preempt_enable(); goto finish;
  }
  c->early_value = READ_ONCE(*f->address); WRITE_ONCE(*f->address, PX3_PRE);
  asm volatile("mfence" : : : "memory");
  c->early_a = READ_ONCE(*f->direct_a); c->early_b = READ_ONCE(*f->direct_b);
  c->early_read_a += c->early_value == PX3_A; c->early_read_b += c->early_value == PX3_B;
  c->early_write_a += c->early_a == PX3_PRE && c->early_b == PX3_B;
  c->early_write_b += c->early_a == PX3_A && c->early_b == PX3_PRE;
  smp_store_release(&f->early_done, 1);
  if (!await_irqoff(f, &f->probe)) {
   c->timeouts++; local_irq_restore(flags); preempt_enable(); goto finish;
  }
  c->pre_ack_errors += smp_load_acquire(&f->ack) != 0;
  c->pre_value = READ_ONCE(*f->address); WRITE_ONCE(*f->address, PX3_QUEUED);
  asm volatile("mfence" : : : "memory");
  c->pre_a = READ_ONCE(*f->direct_a); c->pre_b = READ_ONCE(*f->direct_b);
  c->pre_read_a += c->pre_value == c->early_a; c->pre_read_b += c->pre_value == c->early_b;
  c->pre_write_a += c->pre_a == PX3_QUEUED && c->pre_b == c->early_b;
  c->pre_write_b += c->pre_a == c->early_a && c->pre_b == PX3_QUEUED;
  c->pre_ack_errors += smp_load_acquire(&f->ack) != 0;
  c->context_changed += pc != preempt_count() || !irqs_disabled() ||
              depth != READ_ONCE(current->pagefault_disabled) || rcu != rcu_preempt_depth();
  local_irq_restore(flags); preempt_enable();
  if (!await(f, &f->ack)) { c->timeouts++; goto finish; }
  preempt_disable(); local_irq_save(flags);
  pc = preempt_count(); rcu = rcu_preempt_depth();
  c->post_value = READ_ONCE(*f->address); WRITE_ONCE(*f->address, PX3_POST);
  asm volatile("mfence" : : : "memory");
  c->post_a = READ_ONCE(*f->direct_a); c->post_b = READ_ONCE(*f->direct_b);
  c->post_read_errors += c->post_value != c->pre_b;
  c->post_write_errors += c->post_a != c->pre_a || c->post_b != PX3_POST;
  c->after = READ_ONCE(current->pagefault_disabled);
  c->context_changed += pc != preempt_count() || !irqs_disabled() ||
                       depth != c->after || rcu != rcu_preempt_depth();
  c->errors += raw_smp_processor_id() != f->cpu || c->before != f->phase * 2 ||
              c->warm != PX3_A || (c->early_value != PX3_A && c->early_value != PX3_B) ||
              !((c->early_a == PX3_PRE && c->early_b == PX3_B) ||
                (c->early_a == PX3_A && c->early_b == PX3_PRE)) ||
              (c->pre_value != c->early_a && c->pre_value != c->early_b) ||
              !((c->pre_a == PX3_QUEUED && c->pre_b == c->early_b) ||
                (c->pre_a == c->early_a && c->pre_b == PX3_QUEUED));
  c->calls++;
  local_irq_restore(flags); preempt_enable();
finish:
  for (j = 0; j < f->phase * 2; j++) pagefault_enable();
  WRITE_ONCE(f->go, 0); smp_store_release(&f->done, 1);
  if (READ_ONCE(f->abort)) goto parked;
 }
parked:
 while (!kthread_should_stop()) schedule_timeout_uninterruptible(1);
 return 0;
}
static long invoke(struct file *file, unsigned cmd, unsigned long arg)
{
 struct px3_request *r;
 struct fixture *f;
 unsigned cpu, phase, round, level;
 long err = 0;
 if (cmd != PX3_RUN || num_online_cpus() != 4 || raw_smp_processor_id() != 0) return -EINVAL;
 r = kzalloc(sizeof(*r), GFP_KERNEL); f = kzalloc(sizeof(*f), GFP_KERNEL);
 if (!r || !f) { kfree(r); kfree(f); return -ENOMEM; }
 mutex_lock(&control_lock);
 f->a = alloc_page(GFP_KERNEL); f->b = alloc_page(GFP_KERNEL);
 if (!f->a || !f->b) { err = -ENOMEM; goto out; }
 f->address = vmap(&f->a, 1, VM_MAP, PAGE_KERNEL);
 if (!f->address) { err = -ENOMEM; goto out; }
 f->ptep = lookup_address((unsigned long)f->address, &level);
 if (!f->ptep || level != PG_LEVEL_4K || !pte_present(*f->ptep) || !pte_write(*f->ptep)) {
  err = -EINVAL; goto out;
 }
 f->original = READ_ONCE(*f->ptep); f->target = pfn_pte(page_to_pfn(f->b), PAGE_KERNEL);
 f->direct_a = page_address(f->a); f->direct_b = page_address(f->b);
 r->address = (unsigned long)f->address; r->pfn_a = page_to_pfn(f->a); r->pfn_b = page_to_pfn(f->b);
 r->original_pte = pte_val(f->original); r->b_pte = pte_val(f->target);
 for (cpu = 1; cpu < 4 && !err; cpu++) for (phase = 0; phase < 2 && !err; phase++) {
  struct task_struct *task;
  struct px3_cell *c = &r->cell[(cpu-1)*2+phase];
  f->cpu = cpu; f->phase = phase; f->cell = c;
  f->go = f->warm = f->early_probe = f->early_done = f->probe = f->ack = f->done = f->abort = 0;
  INIT_CSD(&f->csd, acknowledge, f);
  task = kthread_create_on_cpu(worker, f, cpu, "px3-tlb/%u");
  if (IS_ERR(task)) { err = PTR_ERR(task); break; }
  wake_up_process(task);
  for (round = 0; round < PX3_ROUNDS; round++) {
   WRITE_ONCE(*f->direct_a, PX3_A); WRITE_ONCE(*f->direct_b, PX3_B);
   f->warm = f->early_probe = f->early_done = f->probe = f->ack = f->done = 0;
   smp_store_release(&f->go, 1);
   if (!await(f, &f->warm)) { err = -ETIMEDOUT; break; }
   set_pte(f->ptep, f->target); asm volatile("mfence" : : : "memory");
   smp_store_release(&f->early_probe, 1);
   if (!await(f, &f->early_done)) { err = -ETIMEDOUT; break; }
   err = smp_call_function_single_async(cpu, &f->csd);
   if (err) { WRITE_ONCE(f->abort, 1); break; }
   c->queued++; c->pending_returns += !smp_load_acquire(&f->ack);
   smp_store_release(&f->probe, 1);
   if (!await(f, &f->done)) { err = -ETIMEDOUT; break; }
   /* Restore A and finish the previous callback before reusing its CSD. */
   set_pte(f->ptep, f->original); asm volatile("mfence" : : : "memory");
   err = smp_call_function_single(cpu, invalidate, f, 1);
   if (err) break;
  }
  WRITE_ONCE(f->abort, 1); smp_store_release(&f->early_probe, 1); smp_store_release(&f->probe, 1);
  kthread_stop(task);
  set_pte(f->ptep, f->original); asm volatile("mfence" : : : "memory");
  smp_call_function_single(cpu, invalidate, f, 1);
 }
 on_each_cpu(invalidate, f, 1);
 r->carrier_error = err;
 if (copy_to_user((void __user *)arg, r, sizeof(*r))) err = -EFAULT;
 else err = 0;
out:
 if (f->address) vunmap(f->address);
 if (f->b) __free_page(f->b);
 if (f->a) __free_page(f->a);
 mutex_unlock(&control_lock); kfree(f); kfree(r); return err;
}
static const struct file_operations operations = { .owner = THIS_MODULE, .unlocked_ioctl = invoke };
static struct miscdevice device = { .minor = MISC_DYNAMIC_MINOR, .name = "px3-remote-tlb", .fops = &operations };
static int __init start(void) { return misc_register(&device); }
static void __exit stop(void) { misc_deregister(&device); }
module_init(start); module_exit(stop); MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: queued remote invalidation versus explicit completion");
