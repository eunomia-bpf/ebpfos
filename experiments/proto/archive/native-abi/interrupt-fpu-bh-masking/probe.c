// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: task FPU permission does not transfer to its hard IRQ. */
#include <linux/module.h>
#include <linux/kthread.h>
#include <linux/completion.h>
#include <linux/hrtimer.h>
#include <linux/ktime.h>
#include <asm/fpu/api.h>

#define TRIALS 64
static struct task_struct *worker_task;
static DECLARE_COMPLETION(done);
static struct hrtimer timer;
static unsigned int delivered, failures, interrupts, allowed_calls, guarded_skips;
static u64 pattern[2], callback[2];
struct observation {
 unsigned int depth, task_cpu, task_pc, task_irq, task_usable, task_soft;
 unsigned int irq_cpu, irq_pc, irq_soft, irq_hard, irq_disabled, irq_usable;
 unsigned int action, inside_fpu_usable, callback_words, irq_context_errors;
 unsigned int scope_context_errors, timeout;
 u64 wait_ns;
};
static struct observation *active;

static enum hrtimer_restart tick(struct hrtimer *unused)
{
 struct observation *r = active;
 r->irq_cpu = raw_smp_processor_id(); r->irq_pc = preempt_count();
 r->irq_soft = softirq_count(); r->irq_hard = in_hardirq();
 r->irq_disabled = irqs_disabled(); r->irq_usable = irq_fpu_usable();
 if (r->irq_usable) {
  kernel_fpu_begin(); r->inside_fpu_usable = irq_fpu_usable();
  /* Kbuild disables generated SIMD; these are the only XMM accesses. */
  asm volatile("movdqu %1, %%xmm0\n\tmovdqu %%xmm0, %0"
               : "=m"(callback) : "m"(pattern) : "memory");
  kernel_fpu_end(); r->action = 1; ++allowed_calls;
 } else {
  r->action = 2; ++guarded_skips;
 }
 r->irq_context_errors = r->irq_pc != preempt_count() || r->irq_cpu != raw_smp_processor_id() ||
                         r->irq_soft != softirq_count() || !irqs_disabled() ||
                         r->irq_usable != irq_fpu_usable();
 ++interrupts;
 smp_store_release(&delivered, 1);
 return HRTIMER_NORESTART;
}
static int worker(void *unused)
{
 unsigned int mode, trial, phase, depth, cases = 0, stages = 0;
 pr_info("PX3_BHFPU_SETUP online_cpus=%u debug_fpu=%u preempt_rt=%u\n",
         num_online_cpus(), IS_ENABLED(CONFIG_X86_DEBUG_FPU), IS_ENABLED(CONFIG_PREEMPT_RT));
 for (mode = 0; mode < 3; ++mode)
  for (trial = 0; trial < TRIALS; ++trial) {
   struct observation records[3];
   unsigned int pc = preempt_count(), irq = irqs_disabled(), usable = irq_fpu_usable();
   unsigned int ambient_context_errors;
   memset(records, 0, sizeof(records));
   preempt_disable();
   for (depth = 0; depth < mode; ++depth) local_bh_disable();
   for (phase = 0; phase <= mode; ++phase) {
    struct observation *r = &records[phase];
    unsigned int word;
    u64 begin;
    if (phase) local_bh_enable();
    r->depth = mode - phase;
    r->task_cpu = raw_smp_processor_id(); r->task_pc = preempt_count();
    r->task_irq = irqs_disabled(); r->task_usable = irq_fpu_usable(); r->task_soft = softirq_count();
    for (word = 0; word < 2; ++word) {
     pattern[word] = 0x6500000000000000ULL | ((u64)mode << 16) | ((u64)trial << 8) | (phase << 4) | word;
     callback[word] = 0;
    }
    active = r; delivered = 0;
    begin = ktime_get_ns();
    hrtimer_start(&timer, ns_to_ktime(500000), HRTIMER_MODE_REL_PINNED_HARD);
    while (!smp_load_acquire(&delivered)) {
     if (ktime_get_ns() - begin > NSEC_PER_SEC) { r->timeout = 1; break; }
     cpu_relax();
    }
    r->wait_ns = ktime_get_ns() - begin;
    hrtimer_cancel(&timer); /* Join before reusing the observation and words. */
    for (word = 0; word < 2; ++word) r->callback_words += callback[word] == pattern[word];
    r->scope_context_errors = r->task_cpu != raw_smp_processor_id() || r->task_pc != preempt_count() ||
                              r->task_soft != softirq_count() || r->task_irq != irqs_disabled() ||
                              r->task_usable != irq_fpu_usable();
    ++stages;
   }
   preempt_enable();
   ambient_context_errors = pc != preempt_count() || irq != irqs_disabled() || usable != irq_fpu_usable();
   ++cases;
   for (phase = 0; phase <= mode; ++phase) {
    struct observation *r = &records[phase];
    bool expect_allowed = !r->depth;
    failures += !!(ambient_context_errors || r->scope_context_errors || r->irq_context_errors || r->timeout ||
                  !r->task_usable || r->task_irq || r->task_soft != 512 * r->depth ||
                  !r->irq_hard || !r->irq_disabled || r->irq_cpu != r->task_cpu ||
                  r->irq_soft != r->task_soft || r->irq_usable != expect_allowed ||
                  r->action != (expect_allowed ? 1 : 2) || r->inside_fpu_usable ||
                  r->callback_words != (expect_allowed ? 2 : 0));
    pr_info("PX3_BHFPU_CASE mode=%u trial=%u phase=%u depth=%u task_cpu=%u task_pc=%u task_irq=%u task_usable=%u task_soft=%u irq_cpu=%u irq_pc=%u irq_soft=%u irq_hard=%u irq_disabled=%u irq_usable=%u action=%u inside_fpu_usable=%u callback_words=%u irq_context_errors=%u scope_context_errors=%u ambient_context_errors=%u timeout=%u wait_ns=%llu\n",
            mode, trial, phase, r->depth, r->task_cpu, r->task_pc, r->task_irq, r->task_usable,
            r->task_soft, r->irq_cpu, r->irq_pc, r->irq_soft, r->irq_hard, r->irq_disabled,
            r->irq_usable, r->action, r->inside_fpu_usable, r->callback_words, r->irq_context_errors,
            r->scope_context_errors, ambient_context_errors, r->timeout, r->wait_ns);
   }
  }
 pr_info("PX3_BHFPU_RESULT trials=%u stages=%u interrupts=%u allowed_calls=%u guarded_skips=%u failures=%u\n",
         cases, stages, interrupts, allowed_calls, guarded_skips, failures);
 complete(&done);
 while (!kthread_should_stop()) schedule_timeout_interruptible(HZ);
 return 0;
}
static int __init start(void)
{
 int error;
 hrtimer_setup(&timer, tick, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 worker_task = kthread_create(worker, NULL, "px3-bhfpu-reader");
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
MODULE_DESCRIPTION("Prototype: BH masking changes nested hard-interrupt SIMD permission");
