// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: REP MOVSQ fault side and two-pointer iteration progress. */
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

#define TRIALS 16
#define WORDS (PAGE_SIZE / sizeof(u64))
#define GUARD 0xa5a5a5a5a5a5a5a5ULL
static struct task_struct *worker_task;
static DECLARE_COMPLETION(done);
static struct hrtimer timer;
static struct tracepoint *fault_tp;
static struct page *source_page, *destination_page;
static u64 *source, *destination;
static unsigned int delivered, active, direction, mode, expected_stores;
static unsigned int failures, interrupts, faults, successes, stores;
static unsigned int source_faults, destination_faults, both_source_faults, both_destination_faults;
static long source_input, destination_input, window_offset;
static unsigned long input_count;
static u64 seed;
struct observation {
 u64 elapsed_ns, words[4];
 unsigned long remaining;
 long source_output, destination_output, source_advance, destination_advance;
 long fault_offset, frame_source, frame_destination;
 unsigned long frame_count;
 unsigned int returned_df, ambient_df, changed_words, bad_words, source_errors;
 unsigned int fault, entries, fault_side, pf_error;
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
 unsigned long src = (unsigned long)source, dst = (unsigned long)destination;
 unsigned long offset = direction ? -8UL : PAGE_SIZE;
 if (!READ_ONCE(active) || raw_smp_processor_id() != 1 ||
     (address != src + offset && address != dst + offset)) return;
 ++obs.entries; obs.pf_error = error_code;
 obs.fault_side = address == src + offset ? 1 : 2;
 obs.fault_offset = address - (obs.fault_side == 1 ? src : dst);
 obs.frame_source = regs->si - src; obs.frame_destination = regs->di - dst; obs.frame_count = regs->cx;
 obs.saved_df = df(regs->flags); obs.saved_irq = enabled(regs->flags);
 obs.live_df = df(flags_now()); obs.exception_cpu = raw_smp_processor_id();
 obs.exception_pc = preempt_count(); obs.exception_hard = in_hardirq(); obs.exception_irq = irqs_disabled();
}
static void operate(void)
{
 unsigned long src = (unsigned long)source + source_input, dst = (unsigned long)destination + destination_input;
 unsigned long remaining = input_count, returned_flags;
 unsigned int fault = 0, word, iteration;
 long step = direction ? -8 : 8;
 u64 begin;
 obs.cpu = raw_smp_processor_id(); obs.pc = preempt_count(); obs.hard = in_hardirq();
 obs.irq_disabled = irqs_disabled(); obs.pf_disabled = pagefault_disabled();
 begin = ktime_get_ns(); WRITE_ONCE(active, 1);
 /* No C call executes with DF set. Fixup changes status only, not progress. */
#define COPY_WINDOW(prefix, suffix) \
 asm volatile(prefix "1: rep movsq\n\tjmp 3f\n" \
              "2: movl $1, %[fault]\n3: pushfq\n\tpopq %[flags]\n\t" suffix \
              _ASM_EXTABLE(1b, 2b) \
              : "+S"(src), "+D"(dst), "+c"(remaining), \
                [fault] "+&r"(fault), [flags] "=&r"(returned_flags) :: "memory", "cc")
 if (direction) COPY_WINDOW("std\n\t", "cld\n\t");
 else COPY_WINDOW("", "");
#undef COPY_WINDOW
 WRITE_ONCE(active, 0); obs.elapsed_ns = ktime_get_ns() - begin;
 obs.fault = fault; obs.remaining = remaining;
 obs.source_output = src - (unsigned long)source; obs.destination_output = dst - (unsigned long)destination;
 obs.source_advance = obs.source_output - source_input; obs.destination_advance = obs.destination_output - destination_input;
 obs.returned_df = df(returned_flags); obs.ambient_df = df(flags_now());
 for (word = 0; word < WORDS; ++word) {
  u64 expected = GUARD;
  for (iteration = 0; iteration < expected_stores; ++iteration)
   if (word * 8 == destination_input + step * iteration)
    expected = seed ^ ((source_input + step * iteration) / 8);
  obs.changed_words += READ_ONCE(destination[word]) != GUARD;
  obs.bad_words += READ_ONCE(destination[word]) != expected;
  obs.source_errors += READ_ONCE(source[word]) != (seed ^ word);
 }
 for (word = 0; word < 4; ++word) obs.words[word] = READ_ONCE(destination[window_offset / 8 + word]);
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
   for (mode = 0; mode < 8; ++mode)
    for (trial = 0; trial < TRIALS; ++trial) {
     unsigned int original_pc = preempt_count(), original_irq = irqs_disabled();
     unsigned int original_pf = pagefault_disabled(), cpu, pc, timeout = 0, errors, word;
     unsigned int expected_fault = mode != 0 && mode != 4;
     unsigned int partial = mode >= 1 && mode <= 3, both = mode == 3 || mode == 5;
     unsigned int source_bad = mode == 1 || mode == 3 || mode == 4 || mode == 5 || mode == 6;
     unsigned int destination_bad = mode == 2 || mode == 3 || mode == 4 || mode == 5 || mode == 7;
     long mapped_offset = direction ? 88 : 64, boundary_offset = direction ? 8 : PAGE_SIZE - 16;
     long guard_offset = direction ? -8 : PAGE_SIZE, expected_advance, expected_source, expected_destination;
     unsigned long expected_remaining;
     u64 begin, wait_ns = 0;
     memset(&obs, 0, sizeof(obs)); delivered = 0;
     seed = 0x7373737373000000ULL | ((u64)trial << 16);
     for (word = 0; word < WORDS; ++word) { source[word] = seed ^ word; destination[word] = GUARD; }
     source_input = source_bad ? (partial ? boundary_offset : guard_offset) : mapped_offset;
     destination_input = destination_bad ? (partial ? boundary_offset : guard_offset) : mapped_offset;
     input_count = mode == 4 ? 0 : mode >= 5 ? 1 : 4;
     expected_stores = mode == 0 ? 4 : partial ? 2 : 0;
     expected_advance = (direction ? -8L : 8L) * expected_stores;
     expected_source = source_input + expected_advance; expected_destination = destination_input + expected_advance;
     expected_remaining = input_count - expected_stores;
     window_offset = destination_bad ? (partial && !direction ? PAGE_SIZE - 32 : 0) : 64;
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
     failures += !!(timeout || errors || obs.bad_words || obs.source_errors || obs.changed_words != expected_stores ||
                   obs.fault != expected_fault || obs.remaining != expected_remaining ||
                   obs.source_output != expected_source || obs.destination_output != expected_destination ||
                   obs.source_advance != expected_advance || obs.destination_advance != expected_advance ||
                   obs.returned_df != direction || obs.ambient_df || obs.entries != expected_fault ||
                   (expected_fault && (obs.fault_side < 1 || obs.fault_side > 2 ||
                    (!both && obs.fault_side != (source_bad ? 1 : 2)) ||
                    obs.pf_error != (obs.fault_side == 1 ? 0 : 2) || obs.fault_offset != guard_offset ||
                    obs.frame_source != expected_source || obs.frame_destination != expected_destination ||
                    obs.frame_count != expected_remaining || obs.saved_df != direction ||
                    obs.saved_irq != !obs.irq_disabled || obs.live_df || obs.exception_cpu != cpu ||
                    obs.exception_pc != obs.pc || obs.exception_hard != obs.hard || !obs.exception_irq)));
     /* Both-invalid cases observe priority rather than assuming one fault side. */
     faults += obs.fault; successes += !obs.fault; stores += obs.changed_words;
     source_faults += obs.fault_side == 1; destination_faults += obs.fault_side == 2;
     both_source_faults += both && obs.fault_side == 1; both_destination_faults += both && obs.fault_side == 2;
     ++cases;
     pr_info("PX3_MOVS_CASE context=%u direction=%u mode=%u trial=%u task_cpu=%u task_pc=%u cpu=%u pc=%u hard=%u irq_disabled=%u pf_disabled=%u cpu_after=%u pc_after=%u hard_after=%u irq_after=%u pf_after=%u source_input=%ld destination_input=%ld input_count=%lu seed=%llu source_output=%ld destination_output=%ld remaining=%lu source_advance=%ld destination_advance=%ld returned_df=%u ambient_df=%u changed_words=%u bad_words=%u source_errors=%u window_offset=%ld word0=%llu word1=%llu word2=%llu word3=%llu fault=%u entries=%u fault_side=%u pf_error=%u fault_offset=%ld frame_source=%ld frame_destination=%ld frame_count=%lu saved_df=%u saved_irq=%u live_df=%u exception_cpu=%u exception_pc=%u exception_hard=%u exception_irq=%u elapsed_ns=%llu wait_ns=%llu context_errors=%u timeout=%u\n",
             context, direction, mode, trial, cpu, pc, obs.cpu, obs.pc, obs.hard, obs.irq_disabled, obs.pf_disabled,
             obs.cpu_after, obs.pc_after, obs.hard_after, obs.irq_after, obs.pf_after, source_input, destination_input,
             input_count, seed, obs.source_output, obs.destination_output, obs.remaining, obs.source_advance,
             obs.destination_advance, obs.returned_df, obs.ambient_df, obs.changed_words, obs.bad_words, obs.source_errors,
             window_offset, obs.words[0], obs.words[1], obs.words[2], obs.words[3], obs.fault, obs.entries,
             obs.fault_side, obs.pf_error, obs.fault_offset, obs.frame_source, obs.frame_destination, obs.frame_count,
             obs.saved_df, obs.saved_irq, obs.live_df, obs.exception_cpu, obs.exception_pc, obs.exception_hard,
             obs.exception_irq, obs.elapsed_ns, wait_ns, errors, timeout);
     if (failures) goto finish;
    }
finish:
 pr_info("PX3_MOVS_RESULT cases=%u interrupts=%u faults=%u successes=%u stores=%u source_faults=%u destination_faults=%u both_source_faults=%u both_destination_faults=%u failures=%u\n",
         cases, interrupts, faults, successes, stores, source_faults, destination_faults,
         both_source_faults, both_destination_faults, failures);
 complete(&done);
 while (!kthread_should_stop()) schedule_timeout_interruptible(HZ);
 return 0;
}
static unsigned int inspect_mapping(u64 *mapping, struct page *page, unsigned int *upper, unsigned int *lower)
{
 pte_t *pte, *upper_pte, *lower_pte;
 unsigned int level, upper_level, lower_level;
 pte = lookup_address((unsigned long)mapping, &level);
 upper_pte = lookup_address((unsigned long)mapping + PAGE_SIZE, &upper_level);
 lower_pte = lookup_address((unsigned long)mapping - 8, &lower_level);
 *upper = upper_pte && pte_present(*upper_pte); *lower = lower_pte && pte_present(*lower_pte);
 return pte && level == PG_LEVEL_4K && pte_present(*pte) && pte_write(*pte) && vmalloc_to_page(mapping) == page;
}
static int __init start(void)
{
 unsigned int source_mapped, destination_mapped, source_upper, source_lower, destination_upper, destination_lower, setup_errors;
 int error = -ENOMEM;
 source_page = alloc_page(GFP_KERNEL | __GFP_ZERO); destination_page = alloc_page(GFP_KERNEL | __GFP_ZERO);
 if (!source_page || !destination_page) goto release;
 source = vmap(&source_page, 1, VM_MAP, PAGE_KERNEL); destination = vmap(&destination_page, 1, VM_MAP, PAGE_KERNEL);
 if (!source || !destination) goto release;
 source_mapped = inspect_mapping(source, source_page, &source_upper, &source_lower);
 destination_mapped = inspect_mapping(destination, destination_page, &destination_upper, &destination_lower);
 setup_errors = !source_mapped || !destination_mapped || source_upper || source_lower || destination_upper || destination_lower;
 pr_info("PX3_MOVS_SETUP online_cpus=%u modes=8 trials=%u source_mapped=%u destination_mapped=%u source_upper=%u source_lower=%u destination_upper=%u destination_lower=%u page_size=%lu setup_errors=%u\n",
         num_online_cpus(), TRIALS, source_mapped, destination_mapped, source_upper, source_lower,
         destination_upper, destination_lower, PAGE_SIZE, setup_errors);
 if (setup_errors) { error = -EINVAL; goto release; }
 for_each_kernel_tracepoint(locate_fault_tracepoint, NULL);
 if (!fault_tp) { error = -ENOENT; goto release; }
 error = tracepoint_probe_register(fault_tp, observe_fault, NULL);
 if (error) goto release;
 hrtimer_setup(&timer, tick, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 worker_task = kthread_create(worker, NULL, "px3-movs-fault");
 if (IS_ERR(worker_task)) { error = PTR_ERR(worker_task); goto unregister; }
 kthread_bind(worker_task, 1);
 wake_up_process(worker_task); wait_for_completion(&done); kthread_stop(worker_task);
 error = failures ? -EINVAL : 0;
unregister:
 tracepoint_probe_unregister(fault_tp, observe_fault, NULL);
 tracepoint_synchronize_unregister();
release:
 if (source) vunmap(source);
 if (destination) vunmap(destination);
 if (source_page) __free_page(source_page);
 if (destination_page) __free_page(destination_page);
 return error;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: REP MOVSQ fault address and two-pointer progress");
