// SPDX-License-Identifier: GPL-2.0
/* Native visible-selector and hidden-base restoration; no FS memory access. */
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
#include <asm/msr.h>
#include <asm/segment.h>

#define TRIALS 8
static struct task_struct *worker_task;
static DECLARE_COMPLETION(done);
static struct hrtimer timer;
static struct page *page;
static void *mapping;
static unsigned int delivered, mode, slot, failures, interrupts, changed_cases;
static u64 inputs[4];
struct observation {
 u64 saved, msr_before, before_base, mid_base, after_base, restored, msr_after, armed, returned, elapsed_ns;
 u16 original_selector, before_selector, mid_selector, after_selector, restored_selector;
 unsigned int cpu, pc, hard, irq_disabled, pf_disabled, window_irq;
 unsigned int cpu_after, pc_after, hard_after, irq_after, pf_after;
};
static struct observation obs;
static void operate(void)
{
 unsigned long irq_flags;
 u64 saved, before_base, mid_base, after_base, restored, begin, input = inputs[slot];
 obs.cpu = raw_smp_processor_id(); obs.pc = preempt_count(); obs.hard = in_hardirq();
 obs.irq_disabled = irqs_disabled(); obs.pf_disabled = pagefault_disabled();
 local_irq_save(irq_flags); obs.window_irq = irqs_disabled();
 rdmsrl(MSR_FS_BASE, obs.msr_before);
 asm volatile("movw %%fs, %0" : "=m"(obs.original_selector));
 begin = ktime_get_ns();
 /* Save the actual kernel-thread state, install a test base without changing
  * its selector, execute one sequence, and restore selector then base before
  * returning to C. GS stays untouched. Mid samples expose descriptor reload. */
#define MIDDLE "rdfsbase %[mid]\n\tmovw %%fs, %[mid_selector]\n\t"
#define LOAD_DS "movw %w[ds], %%fs\n\t"
#define LOAD_NULL "movw %w[selector], %%fs\n\t"
#define EXECUTE(sequence) \
 asm volatile("rdfsbase %[saved]\n\twrfsbase %[input]\n\trdfsbase %[before]\n\t" \
              "movw %%fs, %[before_selector]\n\tpushfq\n\tpopq %[armed]\n\t" \
              sequence "rdfsbase %[after]\n\tmovw %%fs, %[after_selector]\n\t" \
              "pushfq\n\tpopq %[returned]\n\t" LOAD_NULL \
              "wrfsbase %[saved]\n\trdfsbase %[restored]\n" \
              : [saved] "=&r"(saved), [before] "=&r"(before_base), [mid] "=&r"(mid_base), \
                [after] "=&r"(after_base), [restored] "=&r"(restored), \
                [before_selector] "=m"(obs.before_selector), [mid_selector] "=m"(obs.mid_selector), \
                [after_selector] "=m"(obs.after_selector), [armed] "=m"(obs.armed), [returned] "=m"(obs.returned) \
              : [input] "r"(input), [selector] "r"(obs.original_selector), [ds] "r"((u16)__KERNEL_DS) \
              : "memory", "cc")
 if (mode == 0) EXECUTE(LOAD_NULL MIDDLE);
 else if (mode == 1) EXECUTE(LOAD_DS MIDDLE LOAD_NULL);
 else if (mode == 2) EXECUTE(LOAD_DS MIDDLE LOAD_NULL "wrfsbase %[input]\n\t");
 else EXECUTE("wrfsbase %[input]\n\t" LOAD_DS MIDDLE LOAD_NULL);
#undef EXECUTE
#undef LOAD_NULL
#undef LOAD_DS
#undef MIDDLE
 obs.elapsed_ns = ktime_get_ns() - begin;
 obs.saved = saved; obs.before_base = before_base; obs.mid_base = mid_base;
 obs.after_base = after_base; obs.restored = restored;
 rdmsrl(MSR_FS_BASE, obs.msr_after);
 asm volatile("movw %%fs, %0" : "=m"(obs.restored_selector));
 local_irq_restore(irq_flags);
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
  for (mode = 0; mode < 4; ++mode)
   for (slot = 0; slot < 4; ++slot)
    for (trial = 0; trial < TRIALS; ++trial) {
     unsigned int original_pc = preempt_count(), original_irq = irqs_disabled(), original_pf = pagefault_disabled();
     unsigned int cpu, pc, timeout = 0, errors, value_errors, flag_errors;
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
     value_errors = obs.before_base != inputs[slot] || obs.original_selector || obs.before_selector || obs.after_selector ||
                    obs.saved != obs.msr_before || obs.restored != obs.saved || obs.msr_after != obs.saved ||
                    obs.restored_selector != obs.original_selector;
     if (mode) value_errors += obs.mid_base != 0 || obs.mid_selector != __KERNEL_DS ||
                              obs.after_base != (mode == 2 ? inputs[slot] : 0);
     else value_errors += obs.mid_selector || obs.after_base != obs.mid_base; /* Null-load base remains an observation. */
     flag_errors = obs.armed != obs.returned || (obs.armed & 512);
     failures += !!(timeout || errors || value_errors || flag_errors); changed_cases += obs.after_base != inputs[slot]; ++cases;
     pr_info("PX3_FSRESTORE_CASE context=%u mode=%u slot=%u trial=%u task_cpu=%u task_pc=%u cpu=%u pc=%u hard=%u irq_disabled=%u pf_disabled=%u window_irq=%u cpu_after=%u pc_after=%u hard_after=%u irq_after=%u pf_after=%u\n",
             context, mode, slot, trial, cpu, pc, obs.cpu, obs.pc, obs.hard, obs.irq_disabled, obs.pf_disabled, obs.window_irq,
             obs.cpu_after, obs.pc_after, obs.hard_after, obs.irq_after, obs.pf_after);
     pr_info("PX3_FSRESTORE_STATE context=%u mode=%u slot=%u trial=%u input=%llu saved=%llu msr_before=%llu before_base=%llu mid_base=%llu after_base=%llu restored=%llu msr_after=%llu original_selector=%u before_selector=%u mid_selector=%u after_selector=%u restored_selector=%u\n",
             context, mode, slot, trial, inputs[slot], obs.saved, obs.msr_before, obs.before_base, obs.mid_base, obs.after_base,
             obs.restored, obs.msr_after, obs.original_selector, obs.before_selector, obs.mid_selector, obs.after_selector, obs.restored_selector);
     pr_info("PX3_FSRESTORE_TAIL context=%u mode=%u slot=%u trial=%u armed=%llu returned=%llu changed=%u value_errors=%u flag_errors=%u elapsed_ns=%llu wait_ns=%llu context_errors=%u timeout=%u\n",
             context, mode, slot, trial, obs.armed, obs.returned, obs.after_base != inputs[slot], value_errors, flag_errors, obs.elapsed_ns, wait_ns, errors, timeout);
    }
 pr_info("PX3_FSRESTORE_RESULT cases=%u interrupts=%u changed_cases=%u failures=%u\n", cases, interrupts, changed_cases, failures);
 complete(&done);
 while (!kthread_should_stop()) schedule_timeout_interruptible(HZ);
 return 0;
}
static int __init start(void)
{
 unsigned int level, mapped, enabled, setup_errors;
 pte_t *ptep;
 int error;
 enabled = !!(native_read_cr4() & X86_CR4_FSGSBASE);
 if (!boot_cpu_has(X86_FEATURE_FSGSBASE) || !enabled) return -EOPNOTSUPP;
 page = alloc_page(GFP_KERNEL | __GFP_ZERO);
 if (!page) return -ENOMEM;
 mapping = vmap(&page, 1, VM_MAP, PAGE_KERNEL);
 if (!mapping) { error = -ENOMEM; goto release; }
 ptep = lookup_address((unsigned long)mapping, &level);
 mapped = ptep && level == PG_LEVEL_4K && pte_present(*ptep) && vmalloc_to_page(mapping) == page;
 inputs[0] = 0; inputs[1] = 0x89abcdef; inputs[2] = 0x0000000189abcdefULL; inputs[3] = (unsigned long)mapping;
 setup_errors = !mapped;
 pr_info("PX3_FSRESTORE_SETUP online_cpus=%u modes=4 slots=4 trials=%u supported=%u cr4_enabled=%u null_seg_bug=%u kernel_ds=%u mapped=%u mapped_base=%llu setup_errors=%u\n",
         num_online_cpus(), TRIALS, boot_cpu_has(X86_FEATURE_FSGSBASE), enabled, boot_cpu_has_bug(X86_BUG_NULL_SEG), __KERNEL_DS, mapped, inputs[3], setup_errors);
 if (setup_errors) { error = -EINVAL; goto release; }
 hrtimer_setup(&timer, tick, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 worker_task = kthread_create(worker, NULL, "px3-fsrestore");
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
MODULE_DESCRIPTION("Prototype: visible FS selector versus hidden base and restore order");
