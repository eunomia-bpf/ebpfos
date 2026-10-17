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
#include <asm/processor-flags.h>
#include "abi.h"
#define CREATE_TRACE_POINTS
#include "px3_trace.h"
static DEFINE_MUTEX(control_lock);
static struct px3_request *measurement;
static u64 *address, *direct_a, *direct_b;
static unsigned state, flushed;
static atomic_t flush_count;
struct answer { u64 value; int status; };
static noinline struct answer native_load(void)
{
 u64 value = PX3_SENTINEL;
 int status = -EFAULT;
 asm volatile("1: movq %2,%0\nmovl $0,%1\n2:\n"
              _ASM_EXTABLE_TYPE(1b, 2b, EX_TYPE_UACCESS)
              : "+r"(value), "+r"(status) : "m"(*address) : "memory");
 return (struct answer){value, status};
}
static noinline long native_store(void)
{
 int status = -EFAULT;
 u64 value = PX3_WRITE;
 asm volatile("1: movq %2,%1\nxorl %0,%0\n2:\n"
              _ASM_EXTABLE_TYPE(1b, 2b, EX_TYPE_UACCESS)
              : "+r"(status), "=m"(*address) : "r"(value) : "memory", "cc");
 return status;
}
static void invalidate(void *unused)
{
 asm volatile("invlpg (%0)" : : "r"(address) : "memory");
 atomic_inc(&flush_count);
}
static void shootdown(void)
{
 on_each_cpu(invalidate, NULL, 1);
}
static void observe(void *unused)
{
 unsigned phase, cpu = raw_smp_processor_id();
 for (phase = 0; phase < 2; phase++) {
  unsigned index = state * 16 + flushed * 8 + cpu * 2 + phase, j;
  struct px3_native_cell *cell = &measurement->cell[index];
  unsigned pc;
  bool irq;
  int depth, rcu;
  struct answer read;
  long store, read_status = state == 2 ? -EFAULT : 0;
  u64 expected = state == 2 ? 0 : state == 3 ? PX3_B : PX3_A;
  long store_status = state == 1 || state == 2 ? -EFAULT : 0;
  u64 want_a = !store_status && state != 3 ? PX3_WRITE : PX3_A;
  u64 want_b = !store_status && state == 3 ? PX3_WRITE : PX3_B;
  for (j = 0; j < phase * 2; j++) pagefault_disable();
  depth = READ_ONCE(current->pagefault_disabled); rcu = rcu_preempt_depth();
  pc = preempt_count(); irq = irqs_disabled();
  WRITE_ONCE(*direct_a, PX3_A); WRITE_ONCE(*direct_b, PX3_B);
  read = native_load();
  cell->read_status = read.status; cell->value = read.value;
  cell->read_a += read.status == 0 && read.value == PX3_A;
  cell->read_b += read.status == 0 && read.value == PX3_B;
  cell->read_faults += read.status == -EFAULT;
  cell->stale_reads += read.status != read_status ||
                      read.value != (read_status ? PX3_SENTINEL : expected);
  cell->errors += (read.status != 0 && read.status != -EFAULT) ||
                  (!read.status && read.value != PX3_A && read.value != PX3_B) ||
                  (read.status == -EFAULT && read.value != PX3_SENTINEL);
  trace_px3_tlb_transitions_tp((unsigned long)address, index, expected, read_status, depth, rcu);
  store = native_store();
  cell->a = READ_ONCE(*direct_a); cell->b = READ_ONCE(*direct_b);
  cell->store_status = store;
  cell->write_a += !store && cell->a == PX3_WRITE && cell->b == PX3_B;
  cell->write_b += !store && cell->a == PX3_A && cell->b == PX3_WRITE;
  cell->write_faults += store == -EFAULT;
  cell->stale_writes += store != store_status || cell->a != want_a || cell->b != want_b;
  cell->errors += (store != 0 && store != -EFAULT) ||
   (store == -EFAULT && (cell->a != PX3_A || cell->b != PX3_B)) ||
   (!store && !((cell->a == PX3_WRITE && cell->b == PX3_B) ||
                (cell->a == PX3_A && cell->b == PX3_WRITE)));
  if (flushed) cell->errors += read.status != read_status ||
       read.value != (read_status ? PX3_SENTINEL : expected) ||
       store != store_status || cell->a != want_a || cell->b != want_b;
  cell->before = depth; cell->after = READ_ONCE(current->pagefault_disabled); cell->rcu = rcu;
  cell->context_changed += irq != irqs_disabled() || pc != preempt_count() ||
                           rcu != rcu_preempt_depth() || depth != cell->after;
  cell->hard += in_hardirq() != 0; cell->irq_disabled += irq; cell->calls++;
  for (j = 0; j < phase * 2; j++) pagefault_enable();
 }
}
static int observe_all(void)
{
 unsigned cpu;
 for (cpu = 0; cpu < 4; cpu++) {
  int err = smp_call_function_single(cpu, observe, NULL, 1);
  if (err) return err;
 }
 return 0;
}
static long invoke(struct file *file, unsigned cmd, unsigned long arg)
{
 struct px3_request *r;
 struct page *a = NULL, *b = NULL;
 void *map = NULL;
 pte_t *ptep, original, ptes[5];
 unsigned level, round;
 long err = 0;
 if (cmd != PX3_RUN) return -EINVAL;
 if (num_online_cpus() != 4 || raw_smp_processor_id() != 0) return -EINVAL;
 r = kzalloc(sizeof(*r), GFP_KERNEL); if (!r) return -ENOMEM;
 mutex_lock(&control_lock);
 a = alloc_page(GFP_KERNEL); b = alloc_page(GFP_KERNEL);
 if (!a || !b) { err = -ENOMEM; goto out; }
 map = vmap(&a, 1, VM_MAP, PAGE_KERNEL);
 if (!map) { err = -ENOMEM; goto out; }
 ptep = lookup_address((unsigned long)map, &level);
 if (!ptep || level != PG_LEVEL_4K || !pte_present(*ptep) || !pte_write(*ptep)) {
  err = -EINVAL; goto out;
 }
 original = READ_ONCE(*ptep);
 address = map; direct_a = page_address(a); direct_b = page_address(b);
 r->address = (unsigned long)address;
 r->pfn_a = page_to_pfn(a); r->pfn_b = page_to_pfn(b);
 r->mapped = vmalloc_to_page(map) == a;
 r->wp = (read_cr0() & X86_CR0_WP) != 0;
 if (!r->mapped || !r->wp || r->pfn_a == r->pfn_b) { err = -EINVAL; goto out; }
 ptes[0] = original; ptes[1] = pte_wrprotect(original);
 ptes[2] = __pte(0); ptes[3] = pfn_pte(page_to_pfn(b), PAGE_KERNEL); ptes[4] = original;
 measurement = r; atomic_set(&flush_count, 0);
 for (round = 0; round < PX3_ROUNDS; round++) {
  state = 0; flushed = 1;
  set_pte(ptep, original); shootdown();
  err = observe_all(); if (err) break;
  for (state = 1; state < 5; state++) {
   set_pte(ptep, ptes[state]);
   pr_info("PX3_TLB_TRANSITION round=%u state=%u address=%llx pte=%llx\n",
           round, state, r->address, (u64)pte_val(READ_ONCE(*ptep)));
   flushed = 0; err = observe_all(); if (err) break;
   shootdown(); flushed = 1; err = observe_all(); if (err) break;
  }
  if (err) break;
 }
 /* Restore the vmap-owned physical page and invalidate before freeing either page. */
 set_pte(ptep, original); shootdown();
 r->flush_calls = atomic_read(&flush_count); measurement = NULL;
 if (!err && copy_to_user((void __user *)arg, r, sizeof(*r))) err = -EFAULT;
out:
 if (map) vunmap(map);
 if (b) __free_page(b);
 if (a) __free_page(a);
 mutex_unlock(&control_lock); kfree(r); return err;
}
static const struct file_operations operations = { .owner = THIS_MODULE, .unlocked_ioctl = invoke };
static struct miscdevice device = {
 .minor = MISC_DYNAMIC_MINOR, .name = "px3-tlb-transitions", .fops = &operations,
};
static int __init start(void) { return misc_register(&device); }
static void __exit stop(void) { misc_deregister(&device); }
module_init(start); module_exit(stop); MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: test-owned PTE transitions, nofault access and four-CPU INVLPG");
