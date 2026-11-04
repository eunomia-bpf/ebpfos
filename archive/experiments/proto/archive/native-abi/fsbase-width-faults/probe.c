// SPDX-License-Identifier: GPL-2.0
/* Native FS-base width and canonicality control; no access through FS. */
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
#include <asm/extable.h>

#define TRIALS 8
#define BASELINE 0x12345000ULL
#define SENTINEL 0xdecafbad12345678ULL
static struct task_struct *worker_task;
static DECLARE_COMPLETION(done);
static struct hrtimer timer;
static struct page *page;
static void *mapping;
static unsigned int delivered, width, slot, failures, interrupts, fault_cases;
static u64 inputs[6];
struct observation {
 u64 saved, msr_before, read64, read32, restored, msr_after, armed, returned, elapsed_ns;
 u16 selector, selector_after;
 unsigned int fault, cpu, pc, hard, irq_disabled, pf_disabled, window_irq;
 unsigned int cpu_after, pc_after, hard_after, irq_after, pf_after;
};
static struct observation obs;
static void operate(void)
{
 unsigned long irq_flags;
 u64 saved, read64 = SENTINEL, read32 = SENTINEL, restored, begin, input = inputs[slot];
 unsigned int fault = 0;
 obs.cpu = raw_smp_processor_id(); obs.pc = preempt_count(); obs.hard = in_hardirq();
 obs.irq_disabled = irqs_disabled(); obs.pf_disabled = pagefault_disabled();
 local_irq_save(irq_flags); obs.window_irq = irqs_disabled();
 rdmsrl(MSR_FS_BASE, obs.msr_before);
 asm volatile("movw %%fs, %w0" : "=r"(obs.selector));
 begin = ktime_get_ns();
 /* Save, install a known baseline, attempt the selected write, read both
  * widths, and restore inside one assembly block. No C code runs with a
  * changed base. GS and its per-CPU ownership are never changed. */
#define EXECUTE(write) \
 asm volatile("rdfsbase %[saved]\n\twrfsbase %[baseline]\n\t" \
              "pushfq\n\tpopq %[armed]\n1: " write "\n\tjmp 3f\n" \
              "2: movl $1, %[fault]\n3: rdfsbase %[wide]\n\trdfsbase %k[narrow]\n\t" \
              "pushfq\n\tpopq %[returned]\n\twrfsbase %[saved]\n\trdfsbase %[restored]\n" \
              _ASM_EXTABLE(1b, 2b) \
              : [saved] "=&r"(saved), [wide] "+&r"(read64), [narrow] "+&r"(read32), \
                [fault] "+&r"(fault), [restored] "=&r"(restored), \
                [armed] "=m"(obs.armed), [returned] "=m"(obs.returned) \
              : [input] "r"(input), [baseline] "r"(BASELINE) : "memory", "cc")
 if (width) EXECUTE("wrfsbase %[input]");
 else EXECUTE("wrfsbase %k[input]");
#undef EXECUTE
 obs.elapsed_ns = ktime_get_ns() - begin;
 obs.saved = saved; obs.read64 = read64; obs.read32 = read32; obs.restored = restored; obs.fault = fault;
 rdmsrl(MSR_FS_BASE, obs.msr_after);
 asm volatile("movw %%fs, %w0" : "=r"(obs.selector_after));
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
  for (width = 0; width < 2; ++width)
   for (slot = 0; slot < 6; ++slot)
    for (trial = 0; trial < TRIALS; ++trial) {
     unsigned int original_pc = preempt_count(), original_irq = irqs_disabled(), original_pf = pagefault_disabled();
     unsigned int cpu, pc, timeout = 0, errors, value_errors, flag_errors, expected_fault = width && slot == 5;
     u64 expected = expected_fault ? BASELINE : width ? inputs[slot] : (u32)inputs[slot];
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
     value_errors = obs.read64 != expected || obs.read32 != (u32)expected || obs.fault != expected_fault ||
                    obs.saved != obs.msr_before || obs.restored != obs.saved || obs.msr_after != obs.saved ||
                    obs.selector_after != obs.selector;
     flag_errors = obs.armed != obs.returned || (obs.armed & 512);
     failures += !!(timeout || errors || value_errors || flag_errors); fault_cases += obs.fault; ++cases;
     pr_info("PX3_FSBASE_CASE context=%u width=%u slot=%u trial=%u task_cpu=%u task_pc=%u cpu=%u pc=%u hard=%u irq_disabled=%u pf_disabled=%u window_irq=%u cpu_after=%u pc_after=%u hard_after=%u irq_after=%u pf_after=%u\n",
             context, width, slot, trial, cpu, pc, obs.cpu, obs.pc, obs.hard, obs.irq_disabled, obs.pf_disabled, obs.window_irq,
             obs.cpu_after, obs.pc_after, obs.hard_after, obs.irq_after, obs.pf_after);
     pr_info("PX3_FSBASE_STATE context=%u width=%u slot=%u trial=%u input=%llu baseline=%llu sentinel=%llu saved=%llu msr_before=%llu read64=%llu read32=%llu restored=%llu msr_after=%llu selector=%u selector_after=%u\n",
             context, width, slot, trial, inputs[slot], BASELINE, SENTINEL, obs.saved, obs.msr_before, obs.read64, obs.read32,
             obs.restored, obs.msr_after, obs.selector, obs.selector_after);
     pr_info("PX3_FSBASE_TAIL context=%u width=%u slot=%u trial=%u fault=%u armed=%llu returned=%llu value_errors=%u flag_errors=%u elapsed_ns=%llu wait_ns=%llu context_errors=%u timeout=%u\n",
             context, width, slot, trial, obs.fault, obs.armed, obs.returned, value_errors, flag_errors, obs.elapsed_ns, wait_ns, errors, timeout);
    }
 pr_info("PX3_FSBASE_RESULT cases=%u interrupts=%u fault_cases=%u failures=%u\n", cases, interrupts, fault_cases, failures);
 complete(&done);
 while (!kthread_should_stop()) schedule_timeout_interruptible(HZ);
 return 0;
}
static int __init start(void)
{
 unsigned int level, guard_level, mapped, guard_present, enabled, setup_errors;
 pte_t *ptep, *guard_ptep;
 int error;
 enabled = !!(native_read_cr4() & X86_CR4_FSGSBASE);
 if (!boot_cpu_has(X86_FEATURE_FSGSBASE) || !enabled) return -EOPNOTSUPP;
 page = alloc_page(GFP_KERNEL | __GFP_ZERO);
 if (!page) return -ENOMEM;
 mapping = vmap(&page, 1, VM_MAP, PAGE_KERNEL);
 if (!mapping) { error = -ENOMEM; goto release; }
 ptep = lookup_address((unsigned long)mapping, &level);
 guard_ptep = lookup_address((unsigned long)mapping + PAGE_SIZE, &guard_level);
 mapped = ptep && level == PG_LEVEL_4K && pte_present(*ptep) && vmalloc_to_page(mapping) == page;
 guard_present = guard_ptep && pte_present(*guard_ptep);
 inputs[0] = 0; inputs[1] = 0x89abcdef; inputs[2] = 0x0000000189abcdefULL;
 inputs[3] = (unsigned long)mapping; inputs[4] = inputs[3] + PAGE_SIZE; inputs[5] = 0x0100000089abcdefULL;
 setup_errors = !mapped || guard_present;
 pr_info("PX3_FSBASE_SETUP online_cpus=%u widths=2 slots=6 trials=%u supported=%u cr4_enabled=%u mapped=%u guard_present=%u mapped_base=%llu guard_base=%llu setup_errors=%u\n",
         num_online_cpus(), TRIALS, boot_cpu_has(X86_FEATURE_FSGSBASE), enabled, mapped, guard_present, inputs[3], inputs[4], setup_errors);
 if (setup_errors) { error = -EINVAL; goto release; }
 hrtimer_setup(&timer, tick, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 worker_task = kthread_create(worker, NULL, "px3-fsbase");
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
MODULE_DESCRIPTION("Prototype: FS-base operand widths and noncanonical fault status");
