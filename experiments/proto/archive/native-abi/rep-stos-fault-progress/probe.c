// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: REP STOSQ partial effects, restart registers and zero count. */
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
static u64 *mapping;
static unsigned int delivered, active, direction, mode, failures, interrupts, faults, successes, stores;
static long input_offset, window_offset;
static unsigned long input_count;
static u64 value;
struct observation {
 u64 output_value, elapsed_ns, words[4];
 unsigned long remaining;
 long output_offset, advance, fault_offset, frame_offset;
 unsigned long frame_count, frame_value;
 unsigned int returned_df, ambient_df, changed_words, bad_words, fault, entries, pf_error;
 unsigned int cpu, pc, hard, irq_disabled, pf_disabled;
 unsigned int cpu_after, pc_after, hard_after, irq_after, pf_after;
 unsigned int saved_df, saved_irq, live_df, exception_cpu, exception_pc, exception_hard, exception_irq;
};
static struct observation obs;
static unsigned long flags_now(void)
{
 unsigned long flags;
 asm volatile("pushfq; popq %0" : "=r"(flags) :: "memory");
 return flags;
}
static unsigned int df(unsigned long flags) { return !!(flags & (1UL << 10)); }
static unsigned int enabled(unsigned long flags) { return !!(flags & (1UL << 9)); }
static void locate_fault_tracepoint(struct tracepoint *tp, void *unused)
{
 if (!strcmp(tp->name, "page_fault_kernel")) fault_tp = tp;
}
static void observe_fault(void *unused, unsigned long address, struct pt_regs *regs,
                          unsigned long error_code)
{
 unsigned long base = (unsigned long)mapping;
 if (!READ_ONCE(active) || raw_smp_processor_id() != 1 ||
     (address != base - 8 && address != base + PAGE_SIZE)) return;
 ++obs.entries; obs.pf_error = error_code;
 obs.fault_offset = address - base; obs.frame_offset = regs->di - base;
 obs.frame_count = regs->cx; obs.frame_value = regs->ax;
 obs.saved_df = df(regs->flags); obs.saved_irq = enabled(regs->flags);
 obs.live_df = df(flags_now()); obs.exception_cpu = raw_smp_processor_id();
 obs.exception_pc = preempt_count(); obs.exception_hard = in_hardirq(); obs.exception_irq = irqs_disabled();
}
static void operate(void)
{
 unsigned long destination = (unsigned long)mapping + input_offset, remaining = input_count;
 unsigned long returned_flags;
 unsigned int fault = 0, word;
 u64 accumulator = value, begin;
 obs.cpu = raw_smp_processor_id(); obs.pc = preempt_count(); obs.hard = in_hardirq();
 obs.irq_disabled = irqs_disabled(); obs.pf_disabled = pagefault_disabled();
 begin = ktime_get_ns(); WRITE_ONCE(active, 1);
 /* No C call executes with DF set. The fixup changes only software status.
  * RCX/RDI keep the CPU's completed-iteration progress. Separate windows
  * avoid an objtool warning for redundant CLD in the already-clear control. */
#define STORE_WINDOW(prefix, suffix) \
 asm volatile(prefix "1: rep stosq\n\tjmp 3f\n" \
              "2: movl $1, %[fault]\n3: pushfq\n\tpopq %[flags]\n\t" suffix \
              _ASM_EXTABLE(1b, 2b) \
              : "+D"(destination), "+c"(remaining), "+a"(accumulator), \
                [fault] "+&r"(fault), [flags] "=&r"(returned_flags) :: "memory", "cc")
 if (direction) STORE_WINDOW("std\n\t", "cld\n\t");
 else STORE_WINDOW("", "");
#undef STORE_WINDOW
 WRITE_ONCE(active, 0); obs.elapsed_ns = ktime_get_ns() - begin;
 obs.fault = fault; obs.remaining = remaining; obs.output_value = accumulator;
 obs.output_offset = destination - (unsigned long)mapping; obs.advance = obs.output_offset - input_offset;
 obs.returned_df = df(returned_flags); obs.ambient_df = df(flags_now());
 for (word = 0; word < WORDS; ++word) {
  unsigned int changed = READ_ONCE(mapping[word]) != GUARD;
  unsigned int expected = mode == 0 ? (word >= 8 && word <= 11) :
                          mode == 1 ? (direction ? word < 2 : word >= WORDS - 2) : 0;
  obs.changed_words += changed;
  obs.bad_words += READ_ONCE(mapping[word]) != (expected ? value : GUARD);
 }
 for (word = 0; word < 4; ++word) obs.words[word] = READ_ONCE(mapping[window_offset / 8 + word]);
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
 unsigned int context, trial, cases = 0;
 for (context = 0; context < 2; ++context)
  for (direction = 0; direction < 2; ++direction)
   for (mode = 0; mode < 4; ++mode)
    for (trial = 0; trial < TRIALS; ++trial) {
     unsigned int original_pc = preempt_count(), original_irq = irqs_disabled();
     unsigned int original_pf = pagefault_disabled(), cpu, pc, timeout = 0, errors, word;
     unsigned int expected_fault = mode == 1 || mode == 3, expected_stores;
     long expected_advance, expected_offset;
     unsigned long expected_remaining;
     u64 begin, wait_ns = 0;
     memset(&obs, 0, sizeof(obs)); delivered = 0;
     for (word = 0; word < WORDS; ++word) mapping[word] = GUARD;
     value = 0x7373737373737300ULL + trial;
     input_offset = mode == 0 ? (direction ? 88 : 64) :
                    mode == 1 ? (direction ? 8 : PAGE_SIZE - 16) : (direction ? -8 : PAGE_SIZE);
     input_count = mode == 2 ? 0 : mode == 3 ? 1 : 4;
     expected_stores = mode == 0 ? 4 : mode == 1 ? 2 : 0;
     expected_advance = (direction ? -8L : 8L) * expected_stores;
     expected_offset = input_offset + expected_advance; expected_remaining = input_count - expected_stores;
     window_offset = mode == 0 ? 64 : mode == 1 && !direction ? PAGE_SIZE - 32 : 0;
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
     failures += !!(timeout || errors || obs.bad_words || obs.changed_words != expected_stores ||
                   obs.output_value != value || obs.fault != expected_fault || obs.remaining != expected_remaining ||
                   obs.output_offset != expected_offset || obs.advance != expected_advance ||
                   obs.returned_df != direction || obs.ambient_df || obs.entries != expected_fault ||
                   (expected_fault && (obs.pf_error != 2 || obs.fault_offset != expected_offset ||
                    obs.frame_offset != expected_offset || obs.frame_count != expected_remaining || obs.frame_value != value ||
                    obs.saved_df != direction || obs.saved_irq != !obs.irq_disabled || obs.live_df ||
                    obs.exception_cpu != cpu || obs.exception_pc != obs.pc || obs.exception_hard != obs.hard || !obs.exception_irq)));
     faults += obs.fault; successes += !obs.fault; stores += obs.changed_words; ++cases;
     pr_info("PX3_STOS_CASE context=%u direction=%u mode=%u trial=%u task_cpu=%u task_pc=%u cpu=%u pc=%u hard=%u irq_disabled=%u pf_disabled=%u cpu_after=%u pc_after=%u hard_after=%u irq_after=%u pf_after=%u input_offset=%ld input_count=%lu value=%llu output_value=%llu output_offset=%ld remaining=%lu advance=%ld returned_df=%u ambient_df=%u changed_words=%u bad_words=%u window_offset=%ld word0=%llu word1=%llu word2=%llu word3=%llu fault=%u entries=%u pf_error=%u fault_offset=%ld frame_offset=%ld frame_count=%lu frame_value=%lu saved_df=%u saved_irq=%u live_df=%u exception_cpu=%u exception_pc=%u exception_hard=%u exception_irq=%u elapsed_ns=%llu wait_ns=%llu context_errors=%u timeout=%u\n",
             context, direction, mode, trial, cpu, pc, obs.cpu, obs.pc, obs.hard, obs.irq_disabled, obs.pf_disabled,
             obs.cpu_after, obs.pc_after, obs.hard_after, obs.irq_after, obs.pf_after, input_offset, input_count,
             value, obs.output_value, obs.output_offset, obs.remaining, obs.advance, obs.returned_df, obs.ambient_df,
             obs.changed_words, obs.bad_words, window_offset, obs.words[0], obs.words[1], obs.words[2], obs.words[3],
             obs.fault, obs.entries, obs.pf_error, obs.fault_offset, obs.frame_offset, obs.frame_count, obs.frame_value,
             obs.saved_df, obs.saved_irq, obs.live_df, obs.exception_cpu, obs.exception_pc, obs.exception_hard,
             obs.exception_irq, obs.elapsed_ns, wait_ns, errors, timeout);
     if (failures) goto finish;
    }
finish:
 pr_info("PX3_STOS_RESULT cases=%u interrupts=%u faults=%u successes=%u stores=%u failures=%u\n",
         cases, interrupts, faults, successes, stores, failures);
 complete(&done);
 while (!kthread_should_stop()) schedule_timeout_interruptible(HZ);
 return 0;
}
static int __init start(void)
{
 pte_t *base_pte, *upper_pte, *lower_pte;
 unsigned int level, upper_level, lower_level, mapped, upper_present, lower_present, setup_errors;
 int error;
 page = alloc_page(GFP_KERNEL | __GFP_ZERO);
 if (!page) return -ENOMEM;
 mapping = vmap(&page, 1, VM_MAP, PAGE_KERNEL);
 if (!mapping) { error = -ENOMEM; goto release; }
 base_pte = lookup_address((unsigned long)mapping, &level);
 upper_pte = lookup_address((unsigned long)mapping + PAGE_SIZE, &upper_level);
 lower_pte = lookup_address((unsigned long)mapping - 8, &lower_level);
 mapped = base_pte && level == PG_LEVEL_4K && pte_present(*base_pte) && pte_write(*base_pte) &&
          vmalloc_to_page(mapping) == page;
 upper_present = upper_pte && pte_present(*upper_pte); lower_present = lower_pte && pte_present(*lower_pte);
 setup_errors = !mapped || upper_present || lower_present;
 pr_info("PX3_STOS_SETUP online_cpus=%u modes=4 trials=%u mapped=%u upper_present=%u lower_present=%u page_size=%lu setup_errors=%u\n",
         num_online_cpus(), TRIALS, mapped, upper_present, lower_present, PAGE_SIZE, setup_errors);
 if (setup_errors) { error = -EINVAL; goto release; }
 for_each_kernel_tracepoint(locate_fault_tracepoint, NULL);
 if (!fault_tp) { error = -ENOENT; goto release; }
 error = tracepoint_probe_register(fault_tp, observe_fault, NULL);
 if (error) goto release;
 hrtimer_setup(&timer, tick, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 worker_task = kthread_create(worker, NULL, "px3-stos-progress");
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
MODULE_DESCRIPTION("Prototype: REP STOSQ partial writes and restart register progress");
