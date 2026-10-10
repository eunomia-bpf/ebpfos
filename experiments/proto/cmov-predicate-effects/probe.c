// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: CMOV's predicate gates destination selection, not loading. */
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
#include <asm/pgtable.h>

#define TRIALS 32
#define WORDS (PAGE_SIZE / sizeof(u64))
#define GUARD 0xa5a5a5a5a5a5a5a5ULL
static struct task_struct *worker_task;
static DECLARE_COMPLETION(done);
static struct hrtimer timer;
static struct tracepoint *fault_tp;
static struct page *page;
static u64 *mapping, *source;
static unsigned int delivered, active, form, width, condition;
static unsigned int failures, interrupts, faults, successes, changes;
static u64 before, source_value;
struct observation {
 u64 output, source_after, elapsed_ns;
 unsigned int fault, guards, fault_entries, pf_error, fault_address_matches;
 unsigned int cpu, pc, hard, irq_disabled, pf_disabled;
 unsigned int cpu_after, pc_after, hard_after, irq_after, pf_after;
 unsigned int fault_cpu, fault_hard, fault_irq;
};
static struct observation obs;
static void locate_fault_tracepoint(struct tracepoint *tp, void *unused)
{
 if (!strcmp(tp->name, "page_fault_kernel")) fault_tp = tp;
}
static void observe_fault(void *unused, unsigned long address, struct pt_regs *regs,
                          unsigned long error_code)
{
 if (!READ_ONCE(active) || raw_smp_processor_id() != 1 || address != (unsigned long)READ_ONCE(source)) return;
 ++obs.fault_entries; obs.pf_error = error_code; obs.fault_address_matches = 1;
 obs.fault_cpu = raw_smp_processor_id(); obs.fault_hard = in_hardirq(); obs.fault_irq = irqs_disabled();
}
static void operate(void)
{
 unsigned int fault = 0, word;
 u64 output = before, begin;
 obs.cpu = raw_smp_processor_id(); obs.pc = preempt_count(); obs.hard = in_hardirq();
 obs.irq_disabled = irqs_disabled(); obs.pf_disabled = pagefault_disabled();
 begin = ktime_get_ns(); WRITE_ONCE(active, 1);
 /* Explicit instruction sequences prevent compiler if-conversion of the control.
  * No source load occurs outside the exception-protected instruction. */
 if (width == 8) {
  if (!form) {
   asm volatile("test %[condition], %[condition]\n"
                "1: cmovnzq %[mem], %[output]\n\tjmp 3f\n"
                "2: movl $1, %[fault]\n3:\n" _ASM_EXTABLE(1b, 2b)
                : [output] "+&r"(output), [fault] "+&r"(fault)
                : [condition] "r"(condition), [mem] "m"(*source) : "memory", "cc");
  } else {
   asm volatile("test %[condition], %[condition]\n\tjz 3f\n"
                "1: movq %[mem], %[output]\n\tjmp 3f\n"
                "2: movl $1, %[fault]\n3:\n" _ASM_EXTABLE(1b, 2b)
                : [output] "+&r"(output), [fault] "+&r"(fault)
                : [condition] "r"(condition), [mem] "m"(*source) : "memory", "cc");
  }
 } else {
  if (!form) {
   asm volatile("test %[condition], %[condition]\n"
                "1: cmovnzl %[mem], %k[output]\n\tjmp 3f\n"
                "2: movl $1, %[fault]\n3:\n" _ASM_EXTABLE(1b, 2b)
                : [output] "+&r"(output), [fault] "+&r"(fault)
                : [condition] "r"(condition), [mem] "m"(*(u32 *)source) : "memory", "cc");
  } else {
   asm volatile("test %[condition], %[condition]\n\tjz 3f\n"
                "1: movl %[mem], %k[output]\n\tjmp 3f\n"
                "2: movl $1, %[fault]\n3:\n" _ASM_EXTABLE(1b, 2b)
                : [output] "+&r"(output), [fault] "+&r"(fault)
                : [condition] "r"(condition), [mem] "m"(*(u32 *)source) : "memory", "cc");
  }
 }
 WRITE_ONCE(active, 0); obs.elapsed_ns = ktime_get_ns() - begin;
 obs.output = output; obs.fault = fault;
 /* The selected guard is never read by C; inspect only the allocated source. */
 obs.source_after = READ_ONCE(mapping[WORDS - 1]);
 for (word = 0; word < WORDS - 1; ++word) obs.guards += READ_ONCE(mapping[word]) != GUARD;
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
 unsigned int context, unmapped, trial, cases = 0;
 for (context = 0; context < 2; ++context)
  for (width = 4; width <= 8; width += 4)
   for (form = 0; form < 2; ++form)
    for (unmapped = 0; unmapped < 2; ++unmapped)
     for (condition = 0; condition < 2; ++condition)
      for (trial = 0; trial < TRIALS; ++trial) {
       unsigned int original_pc = preempt_count(), original_irq = irqs_disabled();
       unsigned int original_pf = pagefault_disabled(), cpu, pc, timeout = 0, errors, word;
       unsigned int expected_fault = unmapped && (!form || condition);
       u64 expected, begin, wait_ns = 0;
       memset(&obs, 0, sizeof(obs)); delivered = 0;
       before = 0x5400000000000000ULL + trial;
       source_value = (trial & 1) ? before : 0x6400000012100000ULL + trial;
       for (word = 0; word < WORDS; ++word) mapping[word] = GUARD;
       mapping[WORDS - 1] = source_value;
       source = unmapped ? mapping + WORDS : mapping + WORDS - 1;
       expected = before;
       if (!expected_fault) {
        if (condition) expected = width == 4 ? (u32)source_value : source_value;
        else if (!form && width == 4) expected = (u32)before;
       }
       preempt_disable(); cpu = raw_smp_processor_id(); pc = preempt_count();
       if (context) {
        begin = ktime_get_ns();
        hrtimer_start(&timer, ns_to_ktime(500000), HRTIMER_MODE_REL_PINNED_HARD);
        while (!smp_load_acquire(&delivered) && ktime_get_ns() - begin < 1000000000ULL) cpu_relax();
        wait_ns = ktime_get_ns() - begin; timeout = !smp_load_acquire(&delivered);
       } else operate();
       errors = cpu != 1 || cpu != raw_smp_processor_id() || pc != preempt_count() || irqs_disabled() != original_irq;
       preempt_enable();
       if (context) hrtimer_cancel(&timer);
       errors += preempt_count() != original_pc || irqs_disabled() != original_irq || pagefault_disabled() != original_pf;
       errors += obs.cpu != cpu || obs.cpu_after != obs.cpu || obs.pc_after != obs.pc ||
                 obs.hard_after != obs.hard || obs.irq_after != obs.irq_disabled || obs.pf_after != obs.pf_disabled;
       errors += context ? (!obs.hard || !obs.irq_disabled) : (obs.hard || obs.irq_disabled != original_irq || obs.pc != pc);
       failures += !!(timeout || errors || obs.guards || obs.fault != expected_fault || obs.output != expected ||
                     obs.source_after != source_value || obs.fault_entries != expected_fault ||
                     (expected_fault && (obs.pf_error || !obs.fault_address_matches || obs.fault_cpu != cpu ||
                     obs.fault_hard != obs.hard || !obs.fault_irq)));
       faults += obs.fault; successes += !obs.fault; changes += obs.output != before; ++cases;
       pr_info("PX3_CMOV_CASE context=%u width=%u form=%u unmapped=%u condition=%u trial=%u task_cpu=%u task_pc=%u cpu=%u pc=%u hard=%u irq_disabled=%u pf_disabled=%u cpu_after=%u pc_after=%u hard_after=%u irq_after=%u pf_after=%u before=%llu source_value=%llu output=%llu source_after=%llu fault=%u guards=%u fault_entries=%u pf_error=%u fault_address_matches=%u fault_cpu=%u fault_hard=%u fault_irq=%u elapsed_ns=%llu wait_ns=%llu context_errors=%u timeout=%u\n",
               context, width, form, unmapped, condition, trial, cpu, pc, obs.cpu, obs.pc, obs.hard, obs.irq_disabled,
               obs.pf_disabled, obs.cpu_after, obs.pc_after, obs.hard_after, obs.irq_after, obs.pf_after, before,
               source_value, obs.output, obs.source_after, obs.fault, obs.guards, obs.fault_entries, obs.pf_error,
               obs.fault_address_matches, obs.fault_cpu, obs.fault_hard, obs.fault_irq, obs.elapsed_ns, wait_ns, errors, timeout);
       if (failures) goto finish;
      }
finish:
 pr_info("PX3_CMOV_RESULT cases=%u interrupts=%u faults=%u successes=%u changes=%u failures=%u\n",
         cases, interrupts, faults, successes, changes, failures);
 complete(&done);
 while (!kthread_should_stop()) schedule_timeout_interruptible(HZ);
 return 0;
}
static int __init start(void)
{
 pte_t *base_pte, *guard_pte;
 unsigned int base_level, guard_level, mapped, guard_present, setup_errors;
 int error;
 page = alloc_page(GFP_KERNEL | __GFP_ZERO);
 if (!page) return -ENOMEM;
 mapping = vmap(&page, 1, VM_MAP, PAGE_KERNEL);
 if (!mapping) { error = -ENOMEM; goto release; }
 base_pte = lookup_address((unsigned long)(mapping + WORDS - 1), &base_level);
 guard_pte = lookup_address((unsigned long)(mapping + WORDS), &guard_level);
 mapped = base_pte && base_level == PG_LEVEL_4K && pte_present(*base_pte) && pte_write(*base_pte) &&
          vmalloc_to_page(mapping) == page;
 guard_present = guard_pte && pte_present(*guard_pte);
 setup_errors = !mapped || guard_present;
 pr_info("PX3_CMOV_SETUP online_cpus=%u mapped=%u guard_present=%u operand_offset=%lu page_size=%lu setup_errors=%u\n",
         num_online_cpus(), mapped, guard_present, PAGE_SIZE - sizeof(u64), PAGE_SIZE, setup_errors);
 if (setup_errors) { error = -EINVAL; goto release; }
 for_each_kernel_tracepoint(locate_fault_tracepoint, NULL);
 if (!fault_tp) { error = -ENOENT; goto release; }
 error = tracepoint_probe_register(fault_tp, observe_fault, NULL);
 if (error) goto release;
 hrtimer_setup(&timer, tick, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 worker_task = kthread_create(worker, NULL, "px3-cmov");
 if (IS_ERR(worker_task)) { error = PTR_ERR(worker_task); goto unregister; }
 kthread_bind(worker_task, 1);
 wake_up_process(worker_task); wait_for_completion(&done); kthread_stop(worker_task);
 error = failures ? -EINVAL : 0;
unregister:
 tracepoint_probe_unregister(fault_tp, observe_fault, NULL);
 tracepoint_synchronize_unregister();
release:
 if (mapping) vunmap(mapping);
 __free_page(page);
 return error;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: conditional move source faults and false 32-bit destination effects");
