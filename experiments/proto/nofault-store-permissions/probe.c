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
#include <asm/asm.h>
#include <asm/extable.h>
#include <asm/pgtable.h>
#include <asm/special_insns.h>
#include <asm/processor-flags.h>
#include "abi.h"
#define CREATE_TRACE_POINTS
#include "px3_trace.h"
static DEFINE_MUTEX(control_lock);
static struct hrtimer timer;
static struct px3_request *measurement;
static void *addresses[PX3_CASES];
static unsigned char *window, *read_window;
static unsigned char source[PX3_BUFFER];
static unsigned phase, ticks;
static int done;
/* Native test copy of kernel/mm/maccess.c's store body. The original core
 * symbol is not exported. Keep stock store/fixup macros and source order. */
#define px3_store_loop(dst, src, len, type, label) \
 while (len >= sizeof(type)) { \
  __put_kernel_nofault(dst, src, type, label); \
  instrument_write(dst, sizeof(type)); \
  dst += sizeof(type); src += sizeof(type); len -= sizeof(type); \
 }
static noinline long native_copy(void *dst, const void *src, size_t size)
{
 unsigned long align = 0;
 if (!IS_ENABLED(CONFIG_HAVE_EFFICIENT_UNALIGNED_ACCESS))
  align = (unsigned long)dst | (unsigned long)src;
 pagefault_disable();
 if (!(align & 7)) px3_store_loop(dst, src, size, u64, Efault);
 if (!(align & 3)) px3_store_loop(dst, src, size, u32, Efault);
 if (!(align & 1)) px3_store_loop(dst, src, size, u16, Efault);
 px3_store_loop(dst, src, size, u8, Efault);
 pagefault_enable(); return 0;
Efault:
 pagefault_enable(); return -EFAULT;
}
#define RAW_STORE(name, type, suffix, constant) \
static noinline long name(void *address) \
{ \
 int status = -EFAULT; type value = constant; \
 asm volatile("1: mov" suffix " %2,%1\n" "xorl %0,%0\n2:\n" \
              _ASM_EXTABLE_TYPE(1b, 2b, EX_TYPE_UACCESS) \
              : "+r"(status), "=m"(*(type *)address) \
              : "q"(value) : "memory", "cc"); \
 return status; \
}
RAW_STORE(store8, u8, "b", 0x40)
RAW_STORE(store16, u16, "w", 0x4140)
RAW_STORE(store32, u32, "l", 0x43424140)
RAW_STORE(store64, u64, "q", 0x4746454443424140ULL)
static void measure(unsigned kind, unsigned offset)
{
 struct px3_native_cell *cell = &measurement->cell[kind][phase][offset];
 unsigned variant = measurement->variant, length = px3_length(variant), i;
 int depth = READ_ONCE(current->pagefault_disabled), rcu = rcu_preempt_depth();
 unsigned pc = preempt_count();
 bool irq = irqs_disabled();
 long status;
 u64 expected;
 memset(window, PX3_FILL, PX3_BUFFER);
 cell->before = depth;
 cell->hard += in_hardirq() != 0; cell->irq_disabled += irq;
 switch (variant) {
 case 0: status = store8(addresses[offset]); break;
 case 1: status = store16(addresses[offset]); break;
 case 2: status = store32(addresses[offset]); break;
 case 3: status = store64(addresses[offset]); break;
 default: status = native_copy(addresses[offset], source, length); break;
 }
 cell->after = READ_ONCE(current->pagefault_disabled);
 cell->status = status; cell->faults += status != 0;
 cell->errors += status != (measurement->readonly ? -EFAULT : 0);
 memcpy(cell->data, read_window, PX3_BUFFER);
 for (i = 0; i < PX3_BUFFER; i++) {
  unsigned char want = !measurement->readonly && i >= offset && i < offset + length
                       ? source[i-offset] : PX3_FILL;
  cell->errors += read_window[i] != want;
 }
 cell->load_context_changed += irq != irqs_disabled() || pc != preempt_count() ||
                               rcu != rcu_preempt_depth() || depth != cell->after;
 memcpy(&expected, read_window + offset, sizeof(expected));
 /* The compiled reader always uses the read-only alias, even after RW stores. */
 trace_px3_store_permissions_tp((unsigned long)(read_window + offset), offset,
                               kind, phase, depth, expected);
 cell->entry_context_changed += irq != irqs_disabled() || pc != preempt_count() ||
                                rcu != rcu_preempt_depth() ||
                                depth != READ_ONCE(current->pagefault_disabled);
 for (i = 0; i < PX3_BUFFER; i++) cell->errors += read_window[i] != cell->data[i];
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
 struct page *page;
 void *rw_map = NULL, *ro_map = NULL;
 pte_t *rw_pte, *ro_pte;
 unsigned rw_level, ro_level, i, j, variant, readonly;
 long err = 0;
 if (cmd != PX3_RUN) return -EINVAL;
 if (get_user(variant, &((struct px3_request __user *)arg)->variant) ||
     get_user(readonly, &((struct px3_request __user *)arg)->readonly)) return -EFAULT;
 if (variant >= 6 || readonly > 1) return -EINVAL;
 r = kzalloc(sizeof(*r), GFP_KERNEL); if (!r) return -ENOMEM;
 r->variant = variant; r->readonly = readonly;
 mutex_lock(&control_lock);
 page = alloc_page(GFP_KERNEL);
 if (!page) { err = -ENOMEM; goto unlock; }
 rw_map = vmap(&page, 1, VM_MAP, PAGE_KERNEL);
 ro_map = vmap(&page, 1, VM_MAP, PAGE_KERNEL_RO);
 if (!rw_map || !ro_map) { err = -ENOMEM; goto free_page; }
 rw_pte = lookup_address((unsigned long)rw_map, &rw_level);
 ro_pte = lookup_address((unsigned long)ro_map, &ro_level);
 r->mapped = vmalloc_to_page(rw_map) == page && vmalloc_to_page(ro_map) == page;
 r->same_pfn = rw_pte && ro_pte && rw_level == PG_LEVEL_4K && ro_level == PG_LEVEL_4K &&
               pte_present(*rw_pte) && pte_present(*ro_pte) &&
               pte_pfn(*rw_pte) == pte_pfn(*ro_pte);
 r->ro_writable = ro_pte && pte_write(*ro_pte);
 r->rw_writable = rw_pte && pte_write(*rw_pte);
 r->wp = (read_cr0() & X86_CR0_WP) != 0;
 if (!r->mapped || !r->same_pfn || r->ro_writable || !r->rw_writable || !r->wp) {
  err = -EINVAL; goto free_page;
 }
 window = rw_map + PAGE_SIZE / 2;
 read_window = ro_map + PAGE_SIZE / 2;
 memset(window, PX3_FILL, PX3_BUFFER);
 for (i = 0; i < PX3_CASES; i++) addresses[i] = (readonly ? read_window : window) + i;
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
 if (ro_map) vunmap(ro_map);
 if (rw_map) vunmap(rw_map);
 __free_page(page);
unlock:
 mutex_unlock(&control_lock); kfree(r); return err;
}
static const struct file_operations operations = {
 .owner = THIS_MODULE, .unlocked_ioctl = invoke,
};
static struct miscdevice device = {
 .minor = MISC_DYNAMIC_MINOR, .name = "px3-store-permissions", .fops = &operations,
};
static int __init start(void)
{
 unsigned i;
 for (i = 0; i < PX3_BUFFER; i++) source[i] = 0x40 + i;
 hrtimer_setup(&timer, callback, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 return misc_register(&device);
}
static void __exit stop(void) { misc_deregister(&device); hrtimer_cancel(&timer); }
module_init(start); module_exit(stop); MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: stores through RO/RW aliases and compiled reads through RO alias");
