// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: interrupt C entry closes the caller's SMAP access window. */
#include <linux/module.h>
#include <linux/kthread.h>
#include <linux/completion.h>
#include <linux/hrtimer.h>
#include <linux/ktime.h>
#include <asm/irq_regs.h>
#include <asm/ptrace.h>
#include <asm/cpufeature.h>
#include <asm/processor-flags.h>

#define TRIALS 64
static struct task_struct *worker_task;
static DECLARE_COMPLETION(done);
static struct hrtimer timer;
static unsigned int delivered, failures, interrupts, body_matches, restored_set;
static u64 words[8];
struct observation {
 unsigned long saved_flags, callback_flags, after_flags;
 unsigned int saved_regs, cpu, pc, hard, smap;
 u64 checksum;
};
static struct observation irq;
static unsigned long flags_now(void)
{
 unsigned long flags;
 asm volatile("pushfq; popq %0" : "=r"(flags) :: "memory");
 return flags;
}
static unsigned int ac(unsigned long flags) { return !!(flags & X86_EFLAGS_AC); }
static unsigned int enabled(unsigned long flags) { return !!(flags & X86_EFLAGS_IF); }
static unsigned int smap_now(void)
{
 unsigned long cr4;
 asm volatile("mov %%cr4, %0" : "=r"(cr4));
 return !!(cr4 & X86_CR4_SMAP);
}
static enum hrtimer_restart tick(struct hrtimer *unused)
{
 struct pt_regs *regs = get_irq_regs();
 unsigned int word;
 irq.callback_flags = flags_now(); irq.saved_regs = !!regs;
 if (regs) irq.saved_flags = regs->flags;
 irq.cpu = raw_smp_processor_id(); irq.pc = preempt_count(); irq.hard = in_hardirq(); irq.smap = smap_now();
 /* Ordinary kernel data remains accessible with the callback's live AC clear. */
 for (word = 0; word < ARRAY_SIZE(words); ++word) irq.checksum += READ_ONCE(words[word]);
 irq.after_flags = flags_now();
 ++interrupts;
 smp_store_release(&delivered, 1);
 return HRTIMER_NORESTART;
}
static int worker(void *unused)
{
 unsigned int mode, trial, word, cases = 0;
 pr_info("PX3_AC_SETUP online_cpus=%u smap=%u\n", num_online_cpus(), smap_now());
 if (!smap_now()) { ++failures; goto finish; }
 for (mode = 0; mode < 2; ++mode)
  for (trial = 0; trial < TRIALS; ++trial) {
   unsigned long original_flags = flags_now(), saved_flags, armed_flags, returned_flags, cleared_flags;
   unsigned long left = 10000000UL;
   unsigned int original_pc = preempt_count(), cpu, pc, context_errors, timeout;
   u64 begin, wait_ns, expected_checksum = 0;
   memset(&irq, 0, sizeof(irq)); delivered = 0;
   for (word = 0; word < ARRAY_SIZE(words); ++word) {
    words[word] = 0x100 + trial + word; expected_checksum += words[word];
   }
   preempt_disable(); cpu = raw_smp_processor_id(); pc = preempt_count(); local_irq_save(saved_flags);
   begin = ktime_get_ns();
   hrtimer_start(&timer, ns_to_ktime(500000), HRTIMER_MODE_REL_PINNED_HARD);
   /* No worker C call executes with AC set. Separate paths avoid redundant CLAC.
    * Every path returns to C with AC clear and IRQs off, even on a loop timeout. */
#define WAIT_WINDOW(prefix, suffix) \
   asm volatile(prefix "sti\n\tpushfq\n\tpopq %[armed]\n" \
                "3: cmpl $0, %[delivery]\n\tjne 4f\n\tpause\n\tdecq %[left]\n\tjnz 3b\n" \
                "4: pushfq\n\tpopq %[returned]\n" suffix "cli" \
                : [armed] "=&r"(armed_flags), [returned] "=&r"(returned_flags), [left] "+&r"(left) \
                : [delivery] "m"(delivered) : "memory", "cc")
   if (mode) WAIT_WINDOW("stac\n\t", "clac\n\t");
   else WAIT_WINDOW("", "");
#undef WAIT_WINDOW
   cleared_flags = flags_now(); wait_ns = ktime_get_ns() - begin;
   timeout = !smp_load_acquire(&delivered);
   context_errors = cpu != raw_smp_processor_id() || pc != preempt_count() || ac(cleared_flags) || enabled(cleared_flags);
   local_irq_restore(saved_flags); preempt_enable();
   context_errors += original_pc != preempt_count() || ac(flags_now()) != ac(original_flags) ||
                     enabled(flags_now()) != enabled(original_flags) || !smap_now();
   hrtimer_cancel(&timer); /* Join before publishing or reusing callback storage. */
   restored_set += ac(returned_flags);
   body_matches += irq.checksum == expected_checksum;
   failures += !!(timeout || context_errors || ac(original_flags) || ac(armed_flags) != mode ||
                 !enabled(armed_flags) || !irq.saved_regs || ac(irq.saved_flags) != mode ||
                 !enabled(irq.saved_flags) || ac(irq.callback_flags) || ac(irq.after_flags) || enabled(irq.callback_flags) ||
                 irq.cpu != cpu || !irq.hard || !irq.smap || irq.checksum != expected_checksum ||
                 ac(returned_flags) != mode || !enabled(returned_flags));
   ++cases;
   pr_info("PX3_AC_CASE mode=%u trial=%u task_cpu=%u task_pc=%u original_ac=%u original_irq=%u armed_ac=%u armed_irq=%u saved_regs=%u saved_ac=%u saved_irq=%u callback_ac=%u callback_after_ac=%u callback_irq=%u callback_cpu=%u callback_pc=%u callback_hard=%u callback_smap=%u checksum=%llu expected_checksum=%llu returned_ac=%u returned_irq=%u cleared_ac=%u cleared_irq=%u ambient_ac=%u ambient_smap=%u context_errors=%u timeout=%u wait_ns=%llu\n",
           mode, trial, cpu, pc, ac(original_flags), enabled(original_flags), ac(armed_flags), enabled(armed_flags),
           irq.saved_regs, ac(irq.saved_flags), enabled(irq.saved_flags), ac(irq.callback_flags), ac(irq.after_flags),
           enabled(irq.callback_flags), irq.cpu, irq.pc, irq.hard, irq.smap, irq.checksum, expected_checksum,
           ac(returned_flags), enabled(returned_flags), ac(cleared_flags), enabled(cleared_flags), ac(flags_now()),
           smap_now(), context_errors, timeout, wait_ns);
   if (failures) goto finish;
  }
finish:
 pr_info("PX3_AC_RESULT cases=%u interrupts=%u body_matches=%u restored_set=%u failures=%u\n",
         cases, interrupts, body_matches, restored_set, failures);
 complete(&done);
 while (!kthread_should_stop()) schedule_timeout_interruptible(HZ);
 return 0;
}
static int __init start(void)
{
 int error;
 if (!boot_cpu_has(X86_FEATURE_SMAP)) return -EOPNOTSUPP;
 hrtimer_setup(&timer, tick, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 worker_task = kthread_create(worker, NULL, "px3-smap-ac");
 if (IS_ERR(worker_task)) return PTR_ERR(worker_task);
 error = set_cpus_allowed_ptr(worker_task, cpumask_of(1));
 if (error) { kthread_stop(worker_task); return error; }
 wake_up_process(worker_task); wait_for_completion(&done); kthread_stop(worker_task);
 return failures ? -EINVAL : 0;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: SMAP AC state at interrupt entry and return");
