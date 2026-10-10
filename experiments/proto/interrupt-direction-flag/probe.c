// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: C entry clears DF while the interrupted frame retains it. */
#include <linux/module.h>
#include <linux/kthread.h>
#include <linux/completion.h>
#include <linux/hrtimer.h>
#include <linux/ktime.h>
#include <asm/irq_regs.h>
#include <asm/ptrace.h>

#define TRIALS 64
#define OFFSET 16
#define COPY 16
static struct task_struct *worker_task;
static DECLARE_COMPLETION(done);
static struct hrtimer timer;
static unsigned int delivered, failures, interrupts, copies, restored_set;
static u8 source[64], destination[64];
struct observation {
 unsigned long saved_flags, callback_flags;
 unsigned int saved_regs, cpu, pc, hard, copy_bytes, guards;
 long source_advance, destination_advance;
 unsigned long remaining;
};
static struct observation irq;
static unsigned long flags_now(void)
{
 unsigned long flags;
 asm volatile("pushfq; popq %0" : "=r"(flags) :: "memory");
 return flags;
}
static unsigned int df(unsigned long flags) { return !!(flags & (1UL << 10)); }
static unsigned int enabled(unsigned long flags) { return !!(flags & (1UL << 9)); }
static enum hrtimer_restart tick(struct hrtimer *unused)
{
 struct pt_regs *regs = get_irq_regs();
 u8 *s = source + OFFSET, *d = destination + OFFSET;
 unsigned long count = COPY;
 unsigned int byte;
 irq.callback_flags = flags_now(); irq.saved_regs = !!regs;
 if (regs) irq.saved_flags = regs->flags;
 irq.cpu = raw_smp_processor_id(); irq.pc = preempt_count(); irq.hard = in_hardirq();
 /* Both directions remain inside the guarded arrays if entry were incorrect. */
 asm volatile("rep movsb" : "+S"(s), "+D"(d), "+c"(count) :: "memory");
 irq.source_advance = s - (source + OFFSET); irq.destination_advance = d - (destination + OFFSET);
 irq.remaining = count;
 for (byte = 0; byte < COPY; ++byte)
  irq.copy_bytes += destination[OFFSET + byte] == source[OFFSET + byte];
 for (byte = 0; byte < sizeof(destination); ++byte)
  if (byte < OFFSET || byte >= OFFSET + COPY) irq.guards += destination[byte] != 0xa5;
 ++interrupts; copies += irq.copy_bytes == COPY && !irq.guards;
 smp_store_release(&delivered, 1);
 return HRTIMER_NORESTART;
}
static int worker(void *unused)
{
 unsigned int mode, trial, byte, cases = 0;
 pr_info("PX3_DF_SETUP online_cpus=%u\n", num_online_cpus());
 for (mode = 0; mode < 2; ++mode)
  for (trial = 0; trial < TRIALS; ++trial) {
   unsigned long original_flags = flags_now(), saved_flags, armed_flags, returned_flags, cleared_flags;
   unsigned long left = 10000000UL;
   unsigned int original_pc = preempt_count(), cpu, pc, context_errors, timeout;
   u64 begin, wait_ns;
   memset(&irq, 0, sizeof(irq)); delivered = 0;
   for (byte = 0; byte < sizeof(source); ++byte) {
    source[byte] = 0x40 + byte + trial; destination[byte] = 0xa5;
   }
   preempt_disable(); cpu = raw_smp_processor_id(); pc = preempt_count(); local_irq_save(saved_flags);
   begin = ktime_get_ns();
   hrtimer_start(&timer, ns_to_ktime(500000), HRTIMER_MODE_REL_PINNED_HARD);
   /* No C call executes with DF set. Each path leaves DF clear and IRQs off. */
#define WAIT_WINDOW(prefix, suffix) \
   asm volatile(prefix "sti\n\tpushfq\n\tpopq %[armed]\n" \
                "3: cmpl $0, %[delivery]\n\tjne 4f\n\tpause\n\tdecq %[left]\n\tjnz 3b\n" \
                "4: pushfq\n\tpopq %[returned]\n" suffix "cli" \
                : [armed] "=&r"(armed_flags), [returned] "=&r"(returned_flags), [left] "+&r"(left) \
                : [delivery] "m"(delivered) : "memory", "cc")
   if (mode) WAIT_WINDOW("std\n\t", "cld\n\t");
   else WAIT_WINDOW("", "");
#undef WAIT_WINDOW
   cleared_flags = flags_now(); wait_ns = ktime_get_ns() - begin;
   timeout = !smp_load_acquire(&delivered);
   context_errors = cpu != raw_smp_processor_id() || pc != preempt_count() || df(cleared_flags) ||
                    enabled(cleared_flags);
   local_irq_restore(saved_flags); preempt_enable();
   context_errors += original_pc != preempt_count() || df(flags_now()) != df(original_flags) ||
                     enabled(flags_now()) != enabled(original_flags);
   hrtimer_cancel(&timer); /* Join before publishing or reusing callback storage. */
   restored_set += df(returned_flags);
   failures += !!(timeout || context_errors || df(original_flags) || df(armed_flags) != mode ||
                 !enabled(armed_flags) || !irq.saved_regs || df(irq.saved_flags) != mode ||
                 !enabled(irq.saved_flags) || df(irq.callback_flags) || enabled(irq.callback_flags) ||
                 irq.cpu != cpu || !irq.hard || irq.copy_bytes != COPY || irq.guards ||
                 irq.source_advance != COPY || irq.destination_advance != COPY || irq.remaining ||
                 df(returned_flags) != mode || !enabled(returned_flags));
   ++cases;
   pr_info("PX3_DF_CASE mode=%u trial=%u task_cpu=%u task_pc=%u original_df=%u original_irq=%u armed_df=%u armed_irq=%u saved_regs=%u saved_df=%u saved_irq=%u callback_df=%u callback_irq=%u callback_cpu=%u callback_pc=%u callback_hard=%u copy_bytes=%u source_advance=%ld destination_advance=%ld remaining=%lu copy_guards=%u returned_df=%u returned_irq=%u cleared_df=%u cleared_irq=%u ambient_df=%u context_errors=%u timeout=%u wait_ns=%llu\n",
           mode, trial, cpu, pc, df(original_flags), enabled(original_flags), df(armed_flags), enabled(armed_flags),
           irq.saved_regs, df(irq.saved_flags), enabled(irq.saved_flags), df(irq.callback_flags), enabled(irq.callback_flags),
           irq.cpu, irq.pc, irq.hard, irq.copy_bytes, irq.source_advance, irq.destination_advance, irq.remaining,
           irq.guards, df(returned_flags), enabled(returned_flags), df(cleared_flags), enabled(cleared_flags),
           df(flags_now()), context_errors, timeout, wait_ns);
   if (failures) goto finish;
  }
finish:
 pr_info("PX3_DF_RESULT trials=%u interrupts=%u forward_copies=%u restored_set=%u failures=%u\n",
         cases, interrupts, copies, restored_set, failures);
 complete(&done);
 while (!kthread_should_stop()) schedule_timeout_interruptible(HZ);
 return 0;
}
static int __init start(void)
{
 int error;
 hrtimer_setup(&timer, tick, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 worker_task = kthread_create(worker, NULL, "px3-df-reader");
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
MODULE_DESCRIPTION("Prototype: direction flag normalization and return at hard IRQ entry");
