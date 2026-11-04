// SPDX-License-Identifier: GPL-2.0
/* Native failed selector load with default versus clear-FS recovery. */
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
#include <asm/extable.h>
#include <asm/desc.h>

#define TRIALS 8
static struct task_struct *worker_task;
static DECLARE_COMPLETION(done);
static struct hrtimer timer;
static struct page *page;
static void *mapping;
static unsigned int delivered, mode, base_slot, sel_slot, failures, interrupts, changed_cases, fault_cases;
static u64 inputs[4];
static u16 selectors[4] = {0, __KERNEL_DS, __KERNEL_DS | 3, 0xfff8};
struct observation {
 u64 saved, msr_before, before_base, after_base, restored, msr_after, armed, returned, elapsed_ns;
 u16 original_selector, before_selector, after_selector, restored_selector;
 unsigned int fault, gdt_limit, cpu, pc, hard, irq_disabled, pf_disabled, window_irq;
 unsigned int cpu_after, pc_after, hard_after, irq_after, pf_after;
};
static struct observation obs;
static void operate(void)
{
 unsigned long irq_flags;
 u64 saved, before_base, after_base, restored, begin, input = inputs[base_slot];
 unsigned int fault = 0;
 struct desc_ptr gdtr;
 obs.cpu = raw_smp_processor_id(); obs.pc = preempt_count(); obs.hard = in_hardirq();
 obs.irq_disabled = irqs_disabled(); obs.pf_disabled = pagefault_disabled();
 local_irq_save(irq_flags); obs.window_irq = irqs_disabled();
 store_gdt(&gdtr); obs.gdt_limit = gdtr.size;
 rdmsrl(MSR_FS_BASE, obs.msr_before);
 asm volatile("movw %%fs, %0" : "=m"(obs.original_selector));
 begin = ktime_get_ns();
 /* Same MOV opcode and continuation, differing only in exception-table
  * type. The clear-FS handler is Linux's actual native handler. Restore the
  * original selector then full base before returning to C; GS is untouched. */
#define EXECUTE(type) \
 asm volatile("rdfsbase %[saved]\n\twrfsbase %[input]\n\trdfsbase %[before]\n\t" \
              "movw %%fs, %[before_selector]\n\tpushfq\n\tpopq %[armed]\n" \
              "1: movw %w[attempted], %%fs\n\tjmp 3f\n2: movl $1, %[fault]\n" \
              "3: rdfsbase %[after]\n\tmovw %%fs, %[after_selector]\n\t" \
              "pushfq\n\tpopq %[returned]\n\tmovw %w[selector], %%fs\n\t" \
              "wrfsbase %[saved]\n\trdfsbase %[restored]\n" _ASM_EXTABLE_TYPE(1b, 2b, type) \
              : [saved] "=&r"(saved), [before] "=&r"(before_base), [after] "=&r"(after_base), \
                [restored] "=&r"(restored), [fault] "+&r"(fault), \
                [before_selector] "=m"(obs.before_selector), [after_selector] "=m"(obs.after_selector), \
                [armed] "=m"(obs.armed), [returned] "=m"(obs.returned) \
              : [input] "r"(input), [selector] "r"(obs.original_selector), [attempted] "r"(selectors[sel_slot]) \
              : "memory", "cc")
 if (mode == 0) EXECUTE(EX_TYPE_DEFAULT);
 else EXECUTE(EX_TYPE_CLEAR_FS);
#undef EXECUTE
 obs.elapsed_ns = ktime_get_ns() - begin;
 obs.saved = saved; obs.before_base = before_base; obs.fault = fault;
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
  for (mode = 0; mode < 2; ++mode)
   for (base_slot = 0; base_slot < 4; ++base_slot)
    for (sel_slot = 0; sel_slot < 4; ++sel_slot)
     for (trial = 0; trial < TRIALS; ++trial) {
     unsigned int original_pc = preempt_count(), original_irq = irqs_disabled(), original_pf = pagefault_disabled();
     unsigned int cpu, pc, timeout = 0, errors, value_errors, flag_errors, expected_fault = sel_slot >= 2;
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
     value_errors = obs.before_base != inputs[base_slot] || obs.original_selector || obs.before_selector ||
                    obs.after_selector != (sel_slot == 1 ? __KERNEL_DS : 0) || obs.fault != expected_fault ||
                    obs.saved != obs.msr_before || obs.restored != obs.saved || obs.msr_after != obs.saved ||
                    obs.restored_selector != obs.original_selector || (0xfff8 & ~7) <= obs.gdt_limit;
     if (expected_fault) value_errors += obs.after_base != (mode ? 0 : inputs[base_slot]);
     else if (sel_slot == 1) value_errors += obs.after_base != 0; /* Successful null-load base remains observed. */
     flag_errors = obs.armed != obs.returned || (obs.armed & 512);
     failures += !!(timeout || errors || value_errors || flag_errors); changed_cases += obs.after_base != inputs[base_slot]; fault_cases += obs.fault; ++cases;
     pr_info("PX3_FSFAULT_CASE context=%u mode=%u base_slot=%u sel_slot=%u trial=%u task_cpu=%u task_pc=%u cpu=%u pc=%u hard=%u irq_disabled=%u pf_disabled=%u window_irq=%u cpu_after=%u pc_after=%u hard_after=%u irq_after=%u pf_after=%u\n",
             context, mode, base_slot, sel_slot, trial, cpu, pc, obs.cpu, obs.pc, obs.hard, obs.irq_disabled, obs.pf_disabled, obs.window_irq,
             obs.cpu_after, obs.pc_after, obs.hard_after, obs.irq_after, obs.pf_after);
     pr_info("PX3_FSFAULT_STATE context=%u mode=%u base_slot=%u sel_slot=%u trial=%u input=%llu attempted_selector=%u gdt_limit=%u saved=%llu msr_before=%llu before_base=%llu after_base=%llu restored=%llu msr_after=%llu original_selector=%u before_selector=%u after_selector=%u restored_selector=%u\n",
             context, mode, base_slot, sel_slot, trial, inputs[base_slot], selectors[sel_slot], obs.gdt_limit, obs.saved, obs.msr_before,
             obs.before_base, obs.after_base, obs.restored, obs.msr_after, obs.original_selector, obs.before_selector, obs.after_selector, obs.restored_selector);
     pr_info("PX3_FSFAULT_TAIL context=%u mode=%u base_slot=%u sel_slot=%u trial=%u fault=%u armed=%llu returned=%llu changed=%u value_errors=%u flag_errors=%u elapsed_ns=%llu wait_ns=%llu context_errors=%u timeout=%u\n",
             context, mode, base_slot, sel_slot, trial, obs.fault, obs.armed, obs.returned, obs.after_base != inputs[base_slot], value_errors,
             flag_errors, obs.elapsed_ns, wait_ns, errors, timeout);
    }
 pr_info("PX3_FSFAULT_RESULT cases=%u interrupts=%u changed_cases=%u fault_cases=%u failures=%u\n", cases, interrupts, changed_cases, fault_cases, failures);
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
 pr_info("PX3_FSFAULT_SETUP online_cpus=%u modes=2 bases=4 selectors=4 trials=%u supported=%u cr4_enabled=%u null_seg_bug=%u kernel_ds=%u default_type=%u clear_fs_type=%u mapped=%u mapped_base=%llu setup_errors=%u\n",
         num_online_cpus(), TRIALS, boot_cpu_has(X86_FEATURE_FSGSBASE), enabled, boot_cpu_has_bug(X86_BUG_NULL_SEG), __KERNEL_DS, EX_TYPE_DEFAULT, EX_TYPE_CLEAR_FS, mapped, inputs[3], setup_errors);
 if (setup_errors) { error = -EINVAL; goto release; }
 hrtimer_setup(&timer, tick, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 worker_task = kthread_create(worker, NULL, "px3-fsfault");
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
MODULE_DESCRIPTION("Prototype: failed FS-selector load with distinct native recovery effects");
