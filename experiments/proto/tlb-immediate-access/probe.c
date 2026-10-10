// SPDX-License-Identifier: GPL-2.0
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/interrupt.h>
#include <linux/rcupdate.h>
#include <linux/uaccess.h>
#include <linux/mutex.h>
#include <linux/slab.h>
#include <linux/vmalloc.h>
#include <linux/mm.h>
#include <linux/smp.h>
#include <asm/asm.h>
#include <asm/extable.h>
#include <asm/pgtable.h>
#include <asm/special_insns.h>
#include "abi.h"
struct fixture {
 struct page *a, *b;
 u64 *address, *direct_a, *direct_b;
 pte_t *ptep, original, target[3];
};
static DEFINE_MUTEX(control_lock);
static struct fixture fixture[4];
static struct px3_request *measurement;
struct answer { u64 warm, value; long read_status, store_status; };
static noinline struct answer immediate(struct fixture *f, unsigned target, int flush)
{
 u64 warm, value = PX3_SENTINEL;
 int read_status = -EFAULT, store_status = -EFAULT;
 /* No calls or unrelated loads intervene between warming, changing and
  * probing. MFENCE orders the PTE write without invalidating translation.
  * Every branch restores the original PTE and invalidates before returning. */
 asm volatile(
  "movq (%[address]),%[warm]\n"
  "movq %[warm],(%[address])\n"
  "movq %[newpte],(%[ptep])\n"
  "mfence\n"
  "testl %[flush],%[flush]\njz 5f\ninvlpg (%[address])\n5:\n"
  "1: movq (%[address]),%[value]\nmovl $0,%[read_status]\n2:\n"
  "3: movq %[write],(%[address])\nmovl $0,%[store_status]\n4:\n"
  "movq %[original],(%[ptep])\nmfence\ninvlpg (%[address])\n"
  _ASM_EXTABLE_TYPE(1b, 2b, EX_TYPE_UACCESS)
  _ASM_EXTABLE_TYPE(3b, 4b, EX_TYPE_UACCESS)
  : [warm] "=&r"(warm), [value] "+&r"(value),
    [read_status] "+&r"(read_status), [store_status] "+&r"(store_status)
  : [address] "r"(f->address), [ptep] "r"(f->ptep),
    [newpte] "r"(pte_val(f->target[target])), [original] "r"(pte_val(f->original)),
    [write] "r"((u64)PX3_WRITE), [flush] "r"(flush)
  : "memory", "cc");
 return (struct answer){warm, value, read_status, store_status};
}
static void observe(void *unused)
{
 unsigned cpu = raw_smp_processor_id(), target, flush, phase, round;
 struct fixture *f = &fixture[cpu];
 struct px3_mapping *m = &measurement->mapping[cpu];
 m->parent_depth = READ_ONCE(current->pagefault_disabled);
 m->cr0 = read_cr0(); m->cr4 = __read_cr4();
 for (target = 0; target < 3; target++) for (flush = 0; flush < 2; flush++)
  for (phase = 0; phase < 2; phase++) {
   unsigned index = cpu * 12 + target * 4 + flush * 2 + phase, j;
   struct px3_cell *cell = &measurement->cell[index];
   long expected_read = target == 1 ? -EFAULT : 0;
   u64 expected_value = target == 1 ? PX3_SENTINEL : target == 2 ? PX3_B : PX3_A;
   long expected_store = target == 2 ? 0 : -EFAULT;
   u64 expected_a = PX3_A, expected_b = target == 2 ? PX3_WRITE : PX3_B;
   for (j = 0; j < phase * 2; j++) pagefault_disable();
   for (round = 0; round < PX3_ROUNDS; round++) {
    int depth = READ_ONCE(current->pagefault_disabled), rcu = rcu_preempt_depth();
    unsigned pc = preempt_count();
    bool irq = irqs_disabled();
    struct answer out;
    WRITE_ONCE(*f->direct_a, PX3_A); WRITE_ONCE(*f->direct_b, PX3_B);
    out = immediate(f, target, flush);
    cell->warm = out.warm; cell->value = out.value;
    cell->read_status = out.read_status; cell->store_status = out.store_status;
    cell->a = READ_ONCE(*f->direct_a); cell->b = READ_ONCE(*f->direct_b);
    cell->warm_errors += out.warm != PX3_A;
    cell->read_a += !out.read_status && out.value == PX3_A;
    cell->read_b += !out.read_status && out.value == PX3_B;
    cell->read_faults += out.read_status == -EFAULT;
    cell->write_a += !out.store_status && cell->a == PX3_WRITE && cell->b == PX3_B;
    cell->write_b += !out.store_status && cell->a == PX3_A && cell->b == PX3_WRITE;
    cell->write_faults += out.store_status == -EFAULT;
    cell->stale_reads += out.read_status != expected_read || out.value != expected_value;
    cell->stale_writes += out.store_status != expected_store ||
                          cell->a != expected_a || cell->b != expected_b;
    cell->errors += out.warm != PX3_A ||
     (out.read_status != 0 && out.read_status != -EFAULT) ||
     (!out.read_status && out.value != PX3_A && out.value != PX3_B) ||
     (out.read_status == -EFAULT && out.value != PX3_SENTINEL) ||
     (out.store_status != 0 && out.store_status != -EFAULT) ||
     (out.store_status == -EFAULT && (cell->a != PX3_A || cell->b != PX3_B)) ||
     (!out.store_status && !((cell->a == PX3_WRITE && cell->b == PX3_B) ||
                            (cell->a == PX3_A && cell->b == PX3_WRITE)));
    if (flush) cell->errors += out.read_status != expected_read || out.value != expected_value ||
                   out.store_status != expected_store || cell->a != expected_a || cell->b != expected_b;
    cell->before = depth; cell->after = READ_ONCE(current->pagefault_disabled);
    cell->context_changed += irq != irqs_disabled() || pc != preempt_count() ||
                             rcu != rcu_preempt_depth() || depth != cell->after;
    cell->hard += in_hardirq() != 0; cell->irq_disabled += irq; cell->calls++;
   }
   for (j = 0; j < phase * 2; j++) pagefault_enable();
  }
}
static void invalidate(void *unused)
{
 unsigned i;
 for (i = 0; i < 4; i++)
  asm volatile("invlpg (%0)" : : "r"(fixture[i].address) : "memory");
}
static long invoke(struct file *file, unsigned cmd, unsigned long arg)
{
 struct px3_request *r;
 unsigned cpu, level;
 long err = 0;
 if (cmd != PX3_RUN) return -EINVAL;
 if (num_online_cpus() != 4) return -EINVAL;
 r = kzalloc(sizeof(*r), GFP_KERNEL); if (!r) return -ENOMEM;
 mutex_lock(&control_lock);
 memset(fixture, 0, sizeof(fixture));
 for (cpu = 0; cpu < 4; cpu++) {
  struct fixture *f = &fixture[cpu];
  struct px3_mapping *m = &r->mapping[cpu];
  f->a = alloc_page(GFP_KERNEL); f->b = alloc_page(GFP_KERNEL);
  if (!f->a || !f->b) { err = -ENOMEM; goto out; }
  f->address = vmap(&f->a, 1, VM_MAP, PAGE_KERNEL);
  if (!f->address) { err = -ENOMEM; goto out; }
  f->ptep = lookup_address((unsigned long)f->address, &level);
  if (!f->ptep || level != PG_LEVEL_4K || !pte_present(*f->ptep) || !pte_write(*f->ptep)) {
   err = -EINVAL; goto out;
  }
  f->original = READ_ONCE(*f->ptep);
  f->target[0] = pte_wrprotect(f->original); f->target[1] = __pte(0);
  f->target[2] = pfn_pte(page_to_pfn(f->b), PAGE_KERNEL);
  f->direct_a = page_address(f->a); f->direct_b = page_address(f->b);
  m->address = (unsigned long)f->address; m->pfn_a = page_to_pfn(f->a); m->pfn_b = page_to_pfn(f->b);
  m->original_pte = pte_val(f->original); m->ro_pte = pte_val(f->target[0]);
  m->b_pte = pte_val(f->target[2]); m->mapped = vmalloc_to_page(f->address) == f->a;
 }
 measurement = r;
 for (cpu = 0; cpu < 4; cpu++) {
  err = smp_call_function_single(cpu, observe, NULL, 1);
  if (err) break;
 }
 /* Each block already restored its mapping. Cover all CPUs before cleanup. */
 on_each_cpu(invalidate, NULL, 1); measurement = NULL;
 if (!err && copy_to_user((void __user *)arg, r, sizeof(*r))) err = -EFAULT;
out:
 for (cpu = 0; cpu < 4; cpu++) {
  struct fixture *f = &fixture[cpu];
  if (f->address) vunmap(f->address);
  if (f->b) __free_page(f->b);
  if (f->a) __free_page(f->a);
 }
 mutex_unlock(&control_lock); kfree(r); return err;
}
static const struct file_operations operations = { .owner = THIS_MODULE, .unlocked_ioctl = invoke };
static struct miscdevice device = {
 .minor = MISC_DYNAMIC_MINOR, .name = "px3-tlb-immediate", .fops = &operations,
};
static int __init start(void) { return misc_register(&device); }
static void __exit stop(void) { misc_deregister(&device); }
module_init(start); module_exit(stop); MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: immediate warmed access across test-owned PTE changes");
