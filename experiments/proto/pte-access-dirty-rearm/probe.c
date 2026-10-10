// SPDX-License-Identifier: GPL-2.0
/* Private native mapping: clear hardware A/D bits with and without INVLPG. */
#include <linux/module.h>
#include <linux/kthread.h>
#include <linux/completion.h>
#include <linux/hrtimer.h>
#include <linux/ktime.h>
#include <linux/uaccess.h>
#include <linux/mm.h>
#include <linux/vmalloc.h>
#include <asm/cpufeature.h>
#include <asm/pgtable.h>

#define TRIALS 16
#define WORDS (PAGE_SIZE / sizeof(u64))
#define GUARD 0xa5a5a5a5a5a5a5a5ULL
#define AD_MASK (_PAGE_ACCESSED | _PAGE_DIRTY)
#define BEFORE 0xdecafbad12345678ULL
static struct task_struct *worker_task;
static DECLARE_COMPLETION(done);
static struct hrtimer timer;
static struct page *page;
static u64 *direct;
static void *mapping;
static u8 *target;
static pte_t *ptep, original;
static unsigned int delivered, mode, kind, failures, interrupts, accessed_cases, dirty_cases;
struct observation {
 u64 output, word_after, warm_pte, cleared_pte, after_pte, elapsed_ns;
 unsigned int guards, cpu, pc, hard, irq_disabled, pf_disabled, window_irq;
 unsigned int cpu_after, pc_after, hard_after, irq_after, pf_after;
};
static struct observation obs;
static __always_inline void invalidate(void)
{
 asm volatile("invlpg (%0)" : : "r"(target) : "memory");
}
static void operate(void)
{
 unsigned int word;
 unsigned long irq_flags;
 u64 output = BEFORE, begin;
 pte_t warm, cleared;
 obs.cpu = raw_smp_processor_id(); obs.pc = preempt_count(); obs.hard = in_hardirq();
 obs.irq_disabled = irqs_disabled(); obs.pf_disabled = pagefault_disabled();
 local_irq_save(irq_flags); obs.window_irq = irqs_disabled();
 /* Only this bound worker and its timer access the private alias. Other
  * CPUs use neither its translation nor its leaf PTE. Reset and warm each
  * case separately; the warm store writes the byte already present. */
 set_pte(ptep, __pte(pte_val(original) & ~AD_MASK)); invalidate();
 asm volatile("movb $0xa5, %0" : "=m"(*target) : : "memory");
 asm volatile("mfence" : : : "memory");
 warm = READ_ONCE(*ptep); obs.warm_pte = pte_val(warm);
 cleared = __pte(pte_val(warm) & ~AD_MASK); set_pte(ptep, cleared);
 asm volatile("mfence" : : : "memory");
 obs.cleared_pte = pte_val(READ_ONCE(*ptep));
 if (mode) invalidate();
 begin = ktime_get_ns();
 if (kind == 0) asm volatile("nop" : : : "memory");
 else if (kind == 1) asm volatile("movb %1, %%al" : "+a"(output) : "m"(*target) : "memory");
 else if (kind == 2) asm volatile("movb $0xa5, %0" : "=m"(*target) : : "memory");
 else if (kind == 3) asm volatile("clflush %0" : : "m"(*target) : "memory");
 else if (kind == 4) asm volatile("prefetcht0 %0" : : "m"(*target) : "memory");
 else asm volatile("prefetchnta %0" : : "m"(*target) : "memory");
 /* Record the PTE before any later data inspection. MFENCE brackets the
  * sample; it is not a guaranteed completion rule for a prefetch hint. */
 asm volatile("mfence" : : : "memory");
 obs.after_pte = pte_val(READ_ONCE(*ptep)); obs.elapsed_ns = ktime_get_ns() - begin;
 obs.output = output;
 set_pte(ptep, original); invalidate(); /* Cleanup follows the saved sample. */
 local_irq_restore(irq_flags);
 /* Inspect through the separately retained direct alias, not target. */
 obs.word_after = READ_ONCE(direct[8]);
 for (word = 0; word < WORDS; ++word) obs.guards += READ_ONCE(direct[word]) != GUARD;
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
 unsigned int context, trial, cases = 0, word;
 for (word = 0; word < WORDS; ++word) direct[word] = GUARD;
 for (context = 0; context < 2; ++context)
  for (mode = 0; mode < 2; ++mode)
   for (kind = 0; kind < 6; ++kind)
    for (trial = 0; trial < TRIALS; ++trial) {
     unsigned int original_pc = preempt_count(), original_irq = irqs_disabled(), original_pf = pagefault_disabled();
     unsigned int cpu, pc, timeout = 0, errors, value_errors, pte_errors, after_a, after_d;
     u64 expected = kind == 1 ? (BEFORE & ~255ULL) | 0xa5 : BEFORE;
     u64 begin, wait_ns = 0;
     memset(&obs, 0, sizeof(obs)); delivered = 0;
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
               obs.hard_after != obs.hard || obs.irq_after != obs.irq_disabled || obs.pf_after != obs.pf_disabled || !obs.window_irq;
     errors += context ? (!obs.hard || !obs.irq_disabled) : (obs.hard || obs.irq_disabled != original_irq || obs.pc != pc);
     value_errors = obs.output != expected || obs.word_after != GUARD || obs.guards;
     after_a = !!(obs.after_pte & _PAGE_ACCESSED); after_d = !!(obs.after_pte & _PAGE_DIRTY);
     pte_errors = (obs.warm_pte & AD_MASK) != AD_MASK || (obs.cleared_pte & AD_MASK) ||
                  (obs.cleared_pte & ~AD_MASK) != (pte_val(original) & ~AD_MASK) ||
                  (obs.after_pte & ~AD_MASK) != (pte_val(original) & ~AD_MASK);
     /* Only ordinary accesses after invalidation have asserted A/D results.
      * Prefetch samples and all non-invalidated outcomes remain observations. */
     if (mode && kind == 1) pte_errors += !after_a || after_d;
     if (mode && kind == 2) pte_errors += !after_a || !after_d;
     failures += !!(timeout || errors || value_errors || pte_errors);
     accessed_cases += after_a; dirty_cases += after_d; ++cases;
     pr_info("PX3_PTEAD_CASE context=%u mode=%u kind=%u trial=%u task_cpu=%u task_pc=%u cpu=%u pc=%u hard=%u irq_disabled=%u pf_disabled=%u window_irq=%u cpu_after=%u pc_after=%u hard_after=%u irq_after=%u pf_after=%u\n",
             context, mode, kind, trial, cpu, pc, obs.cpu, obs.pc, obs.hard, obs.irq_disabled, obs.pf_disabled, obs.window_irq,
             obs.cpu_after, obs.pc_after, obs.hard_after, obs.irq_after, obs.pf_after);
     pr_info("PX3_PTEAD_STATE context=%u mode=%u kind=%u trial=%u warm_pte=%llu cleared_pte=%llu after_pte=%llu warm_a=%u warm_d=%u after_a=%u after_d=%u output=%llu word_after=%llu guards=%u\n",
             context, mode, kind, trial, obs.warm_pte, obs.cleared_pte, obs.after_pte,
             !!(obs.warm_pte & _PAGE_ACCESSED), !!(obs.warm_pte & _PAGE_DIRTY), after_a, after_d, obs.output, obs.word_after, obs.guards);
     pr_info("PX3_PTEAD_TAIL context=%u mode=%u kind=%u trial=%u pte_errors=%u value_errors=%u elapsed_ns=%llu wait_ns=%llu context_errors=%u timeout=%u\n",
             context, mode, kind, trial, pte_errors, value_errors, obs.elapsed_ns, wait_ns, errors, timeout);
    }
 pr_info("PX3_PTEAD_RESULT cases=%u interrupts=%u accessed_cases=%u dirty_cases=%u failures=%u\n",
         cases, interrupts, accessed_cases, dirty_cases, failures);
 complete(&done);
 while (!kthread_should_stop()) schedule_timeout_interruptible(HZ);
 return 0;
}
static int __init start(void)
{
 unsigned int level, mapped, setup_errors;
 int error;
 if (!boot_cpu_has(X86_FEATURE_CLFLUSH)) return -EOPNOTSUPP;
 page = alloc_page(GFP_KERNEL | __GFP_ZERO);
 if (!page) return -ENOMEM;
 direct = page_address(page); mapping = vmap(&page, 1, VM_MAP, PAGE_KERNEL);
 if (!mapping) { error = -ENOMEM; goto release; }
 target = (u8 *)mapping + 64; ptep = lookup_address((unsigned long)target, &level);
 mapped = ptep && level == PG_LEVEL_4K && pte_present(*ptep) && pte_write(*ptep) && vmalloc_to_page(target) == page;
 setup_errors = !mapped;
 if (mapped) original = READ_ONCE(*ptep);
 pr_info("PX3_PTEAD_SETUP online_cpus=%u forms=6 invalidation_modes=2 trials=%u clflush_supported=%u mapped=%u page_size=%lu ad_mask=%lu original_pte=%llu setup_errors=%u\n",
         num_online_cpus(), TRIALS, boot_cpu_has(X86_FEATURE_CLFLUSH), mapped, PAGE_SIZE, (unsigned long)AD_MASK, (unsigned long long)pte_val(original), setup_errors);
 if (setup_errors) { error = -EINVAL; goto release; }
 hrtimer_setup(&timer, tick, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 worker_task = kthread_create(worker, NULL, "px3-ptead");
 if (IS_ERR(worker_task)) { error = PTR_ERR(worker_task); goto release; }
 kthread_bind(worker_task, 1);
 wake_up_process(worker_task); wait_for_completion(&done); kthread_stop(worker_task);
 error = failures ? -EINVAL : 0;
release:
 if (mapping) vunmap(mapping);
 __free_page(page);
 return error;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: PTE A/D observations after clearing cached translation bits");
