// SPDX-License-Identifier: GPL-2.0
/* Native control: compare failure still checks destination write permission. */
#include <linux/module.h>
#include <linux/kthread.h>
#include <linux/completion.h>
#include <linux/hrtimer.h>
#include <linux/ktime.h>
#include <linux/uaccess.h>
#include <linux/mm.h>
#include <linux/vmalloc.h>
#include <linux/tracepoint.h>
#include <asm/asm.h>
#include <asm/cpufeature.h>
#include <asm/pgtable.h>
#include <asm/special_insns.h>
#include <asm/processor-flags.h>

#define TRIALS 32
#define WORDS 8
#define GUARD 0xa5a5a5a5a5a5a5a5ULL
static struct task_struct *worker_task;
static DECLARE_COMPLETION(done);
static struct hrtimer timer;
static struct tracepoint *fault_tp;
static unsigned int delivered, active, failures, interrupts, faults, exchanges, mismatches, width;
static struct page *page;
static u64 *writable, *readonly, *operand;
static u64 old_lo, old_hi, input_lo, input_hi, new_lo, new_hi;
struct observation {
 u64 read_lo, read_hi, output_lo, output_hi, memory_lo, memory_hi, alias_lo, alias_hi, elapsed_ns;
 unsigned int cpu, pc, hard, irq_disabled, pf_disabled;
 unsigned int cpu_after, pc_after, hard_after, irq_after, pf_after;
 unsigned int fault, success, guards, fault_entries, pf_error, fault_cpu, fault_hard, fault_irq;
};
static struct observation obs;
static void locate_fault_tracepoint(struct tracepoint *tp, void *unused)
{
 if (!strcmp(tp->name, "page_fault_kernel")) fault_tp = tp;
}
/* Signature is the stock exceptions:page_fault_kernel tracepoint's prototype.
 * Filter the active operand and CPU; observe the hardware error code before fixup. */
static void observe_fault(void *unused, unsigned long address, struct pt_regs *regs,
                          unsigned long error_code)
{
 if (!READ_ONCE(active) || raw_smp_processor_id() != 1 || address != (unsigned long)READ_ONCE(operand)) return;
 ++obs.fault_entries; obs.pf_error = error_code;
 obs.fault_cpu = raw_smp_processor_id(); obs.fault_hard = in_hardirq(); obs.fault_irq = irqs_disabled();
}
static void operate(void)
{
 u64 lo = input_lo, hi = input_hi, begin;
 unsigned int fault = 0, word;
 u8 success;
 obs.cpu = raw_smp_processor_id(); obs.pc = preempt_count(); obs.hard = in_hardirq();
 obs.irq_disabled = irqs_disabled(); obs.pf_disabled = pagefault_disabled();
 /* Ordinary reads succeed through either selected mapping before the operation. */
 obs.read_lo = READ_ONCE(operand[0]); obs.read_hi = READ_ONCE(operand[1]);
 begin = ktime_get_ns(); WRITE_ONCE(active, 1);
 if (width == 8) {
  asm volatile("1: lock cmpxchgq %[new], %[mem]\n\t"
               "setz %[success]\n\tjmp 3f\n"
               "2: movl $1, %[fault]\n\tmovb $0, %[success]\n"
               "3:\n" _ASM_EXTABLE(1b, 2b)
               : [mem] "+m"(operand[0]), "+a"(lo),
                 [success] "=&q"(success), [fault] "+&r"(fault)
               : [new] "r"(new_lo) : "memory", "cc");
 } else {
  /* Default fixup redirects IP without clearing either expected register. */
  asm volatile("1: lock cmpxchg16b %[mem]\n\t"
               "setz %[success]\n\tjmp 3f\n"
               "2: movl $1, %[fault]\n\tmovb $0, %[success]\n"
               "3:\n" _ASM_EXTABLE(1b, 2b)
               : [mem] "+m"(*(u64 (*)[2])operand), "+a"(lo), "+d"(hi),
                 [success] "=&q"(success), [fault] "+&r"(fault)
               : "b"(new_lo), "c"(new_hi) : "memory", "cc");
 }
 WRITE_ONCE(active, 0); obs.elapsed_ns = ktime_get_ns() - begin;
 obs.output_lo = lo; obs.output_hi = hi; obs.fault = fault; obs.success = success;
 obs.memory_lo = READ_ONCE(operand[0]); obs.memory_hi = READ_ONCE(operand[1]);
 obs.alias_lo = READ_ONCE(readonly[2]); obs.alias_hi = READ_ONCE(readonly[3]);
 for (word = 0; word < WORDS; ++word)
  if (word != 2 && word != 3) obs.guards += READ_ONCE(readonly[word]) != GUARD;
 obs.cpu_after = raw_smp_processor_id(); obs.pc_after = preempt_count();
 obs.hard_after = in_hardirq(); obs.irq_after = irqs_disabled(); obs.pf_after = pagefault_disabled();
}
static enum hrtimer_restart tick(struct hrtimer *unused)
{
 operate(); ++interrupts; smp_store_release(&delivered, 1);
 return HRTIMER_NORESTART;
}
static int worker(void *unused)
{
 unsigned int context, mode, trial, cases = 0;
 for (context = 0; context < 2; ++context)
  for (width = 8; width <= 16; width += 8)
   for (mode = 0; mode < 4; ++mode)
    for (trial = 0; trial < TRIALS; ++trial) {
     unsigned int original_pc = preempt_count(), original_irq = irqs_disabled();
     unsigned int original_pf = pagefault_disabled(), cpu, pc, timeout = 0, errors, word;
     unsigned int expected_fault = mode >= 2, expected_success = mode == 0;
     u64 begin, wait_ns = 0, expected_lo, expected_hi, memory_lo, memory_hi;
     memset(&obs, 0, sizeof(obs)); delivered = 0;
     for (word = 0; word < WORDS; ++word) writable[word] = GUARD;
     operand = (mode >= 2 ? readonly : writable) + 2;
     old_lo = 0x6500000000000000ULL + trial; old_hi = 0x6600000000000000ULL + trial;
     new_lo = 0x7500000000000000ULL + trial; new_hi = 0x7600000000000000ULL + trial;
     input_lo = old_lo ^ (mode & 1); input_hi = old_hi ^ (mode & 1);
     writable[2] = old_lo; writable[3] = old_hi;
     preempt_disable(); cpu = raw_smp_processor_id(); pc = preempt_count();
     if (context) {
      begin = ktime_get_ns();
      hrtimer_start(&timer, ns_to_ktime(500000), HRTIMER_MODE_REL_PINNED_HARD);
      while (!smp_load_acquire(&delivered) && ktime_get_ns() - begin < 1000000000ULL) cpu_relax();
      wait_ns = ktime_get_ns() - begin; timeout = !smp_load_acquire(&delivered);
     } else operate();
     errors = cpu != raw_smp_processor_id() || pc != preempt_count() || irqs_disabled() != original_irq;
     preempt_enable();
     if (context) hrtimer_cancel(&timer); /* Join before reading/reusing callback storage. */
     errors += preempt_count() != original_pc || irqs_disabled() != original_irq || pagefault_disabled() != original_pf;
     errors += obs.cpu != cpu || obs.cpu_after != obs.cpu || obs.pc_after != obs.pc ||
               obs.hard_after != obs.hard || obs.irq_after != obs.irq_disabled || obs.pf_after != obs.pf_disabled;
     errors += context ? (!obs.hard || !obs.irq_disabled) : (obs.hard || obs.irq_disabled != original_irq || obs.pc != pc);
     expected_lo = expected_fault ? input_lo : old_lo;
     /* In the 8-byte fixture output_hi is unchanged C bookkeeping, not an instruction result. */
     expected_hi = expected_fault || width == 8 ? input_hi : old_hi;
     memory_lo = expected_success ? new_lo : old_lo;
     memory_hi = expected_success && width == 16 ? new_hi : old_hi;
     failures += !!(timeout || errors || obs.guards || obs.fault != expected_fault || obs.success != expected_success ||
                   obs.read_lo != old_lo || obs.read_hi != old_hi || obs.output_lo != expected_lo || obs.output_hi != expected_hi ||
                   obs.memory_lo != memory_lo || obs.memory_hi != memory_hi || obs.alias_lo != memory_lo || obs.alias_hi != memory_hi ||
                   obs.fault_entries != expected_fault || (expected_fault && (obs.pf_error != 3 || obs.fault_cpu != cpu ||
                   obs.fault_hard != obs.hard || !obs.fault_irq)));
     faults += obs.fault; exchanges += !obs.fault && obs.success; mismatches += !obs.fault && !obs.success; ++cases;
     pr_info("PX3_CXRO_CASE context=%u width=%u mode=%u trial=%u readonly=%u alignment=%lu task_cpu=%u task_pc=%u cpu=%u pc=%u hard=%u irq_disabled=%u pf_disabled=%u cpu_after=%u pc_after=%u hard_after=%u irq_after=%u pf_after=%u read_lo=%llu read_hi=%llu old_lo=%llu old_hi=%llu input_lo=%llu input_hi=%llu output_lo=%llu output_hi=%llu new_lo=%llu new_hi=%llu memory_lo=%llu memory_hi=%llu alias_lo=%llu alias_hi=%llu fault=%u success=%u guards=%u fault_entries=%u pf_error=%u fault_cpu=%u fault_hard=%u fault_irq=%u elapsed_ns=%llu wait_ns=%llu context_errors=%u timeout=%u\n",
             context, width, mode, trial, expected_fault, (unsigned long)operand & 15, cpu, pc, obs.cpu, obs.pc, obs.hard,
             obs.irq_disabled, obs.pf_disabled, obs.cpu_after, obs.pc_after, obs.hard_after, obs.irq_after, obs.pf_after,
             obs.read_lo, obs.read_hi, old_lo, old_hi, input_lo, input_hi, obs.output_lo, obs.output_hi, new_lo, new_hi,
             obs.memory_lo, obs.memory_hi, obs.alias_lo, obs.alias_hi, obs.fault, obs.success, obs.guards, obs.fault_entries,
             obs.pf_error, obs.fault_cpu, obs.fault_hard, obs.fault_irq, obs.elapsed_ns, wait_ns, errors, timeout);
     if (failures) goto finish;
    }
finish:
 pr_info("PX3_CXRO_RESULT cases=%u interrupts=%u faults=%u exchanges=%u mismatches=%u failures=%u\n",
         cases, interrupts, faults, exchanges, mismatches, failures);
 complete(&done);
 while (!kthread_should_stop()) schedule_timeout_interruptible(HZ);
 return 0;
}
static int __init start(void)
{
 pte_t *rw_pte, *ro_pte;
 unsigned int rw_level, ro_level, mapped, same_pfn, rw_write, ro_write, wp, setup_errors;
 int error;
 if (!boot_cpu_has(X86_FEATURE_CX16)) return -EOPNOTSUPP;
 page = alloc_page(GFP_KERNEL | __GFP_ZERO);
 if (!page) return -ENOMEM;
 writable = vmap(&page, 1, VM_MAP, PAGE_KERNEL);
 readonly = vmap(&page, 1, VM_MAP, PAGE_KERNEL_RO);
 if (!writable || !readonly) { error = -ENOMEM; goto release; }
 rw_pte = lookup_address((unsigned long)writable, &rw_level);
 ro_pte = lookup_address((unsigned long)readonly, &ro_level);
 mapped = vmalloc_to_page(writable) == page && vmalloc_to_page(readonly) == page;
 same_pfn = rw_pte && ro_pte && rw_level == PG_LEVEL_4K && ro_level == PG_LEVEL_4K &&
            pte_present(*rw_pte) && pte_present(*ro_pte) && pte_pfn(*rw_pte) == pte_pfn(*ro_pte);
 rw_write = rw_pte && pte_write(*rw_pte); ro_write = ro_pte && pte_write(*ro_pte);
 wp = !!(read_cr0() & X86_CR0_WP);
 setup_errors = !mapped || !same_pfn || !rw_write || ro_write || !wp ||
                ((unsigned long)writable & 15) || ((unsigned long)readonly & 15);
 pr_info("PX3_CXRO_SETUP online_cpus=%u cx16=%u mapped=%u same_pfn=%u rw_writable=%u ro_writable=%u cr0_wp=%u rw_alignment=%lu ro_alignment=%lu page_size=%lu setup_errors=%u\n",
         num_online_cpus(), boot_cpu_has(X86_FEATURE_CX16), mapped, same_pfn, rw_write, ro_write, wp,
         (unsigned long)writable & 15, (unsigned long)readonly & 15, PAGE_SIZE, setup_errors);
 if (setup_errors) { error = -EINVAL; goto release; }
 for_each_kernel_tracepoint(locate_fault_tracepoint, NULL);
 if (!fault_tp) { error = -ENOENT; goto release; }
 error = tracepoint_probe_register(fault_tp, observe_fault, NULL);
 if (error) goto release;
 hrtimer_setup(&timer, tick, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 worker_task = kthread_create(worker, NULL, "px3-cxro");
 if (IS_ERR(worker_task)) { error = PTR_ERR(worker_task); goto unregister; }
 error = set_cpus_allowed_ptr(worker_task, cpumask_of(1));
 if (error) { kthread_stop(worker_task); goto unregister; }
 wake_up_process(worker_task); wait_for_completion(&done); kthread_stop(worker_task);
 error = failures ? -EINVAL : 0;
unregister:
 tracepoint_probe_unregister(fault_tp, observe_fault, NULL);
 tracepoint_synchronize_unregister();
release:
 if (readonly) vunmap(readonly);
 if (writable) vunmap(writable);
 __free_page(page);
 return error;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: compare/exchange write permission even on mismatch");
