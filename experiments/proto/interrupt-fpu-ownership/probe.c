// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: a hard IRQ inherits the interrupted FPU ownership. */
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
static unsigned int mode, delivered, failures, interrupts;
static unsigned int allowed_calls, guarded_skips, deliberate_clobbers;
static u64 original[2], replacement[2], callback[2], returned[2];
struct observation {
 unsigned int cpu, pc, soft, hard, disabled, usable, action, context_errors;
};
static struct observation irq;

/* Kbuild forbids compiler-generated SIMD. These are the only XMM accesses. */
static void load_xmm(const u64 *words)
{
 asm volatile("movdqu %0, %%xmm0" :: "m"(*(const u64 (*)[2])words) : "memory");
}
static void store_xmm(u64 *words)
{
 asm volatile("movdqu %%xmm0, %0" : "=m"(*(u64 (*)[2])words) :: "memory");
}
static enum hrtimer_restart tick(struct hrtimer *unused)
{
 irq.cpu = raw_smp_processor_id(); irq.pc = preempt_count();
 irq.soft = softirq_count(); irq.hard = in_hardirq();
 irq.disabled = irqs_disabled(); irq.usable = irq_fpu_usable();
 if (mode == 0 && irq.usable) {
  kernel_fpu_begin(); load_xmm(replacement); store_xmm(callback); kernel_fpu_end();
  irq.action = 1; ++allowed_calls;
 } else if (mode == 1 && !irq.usable) {
  irq.action = 2; ++guarded_skips;
 } else if (mode == 2 && !irq.usable) {
  /* Deliberate negative: overwrite this test caller's live kernel scratch. */
  load_xmm(replacement); store_xmm(callback);
  irq.action = 3; ++deliberate_clobbers;
 }
 irq.context_errors = irq.pc != preempt_count() || irq.cpu != raw_smp_processor_id() ||
                      irq.soft != softirq_count() || !irqs_disabled() ||
                      irq.usable != irq_fpu_usable();
 ++interrupts;
 smp_store_release(&delivered, 1);
 return HRTIMER_NORESTART;
}
static int worker(void *unused)
{
 unsigned int trial, cases = 0;
 pr_info("PX3_FPU_SETUP online_cpus=%u debug_fpu=%u\n", num_online_cpus(), IS_ENABLED(CONFIG_X86_DEBUG_FPU));
 for (mode = 0; mode < 3; ++mode)
  for (trial = 0; trial < TRIALS; ++trial) {
   unsigned int task_pc, task_irq, task_usable, task_cpu, scope_pc, scope_soft, scope_usable;
   unsigned int end_usable, context_errors, timeout = 0, callback_words = 0;
   unsigned int outer_old = 0, outer_new = 0, word;
   u64 begin, wait_ns;
   memset(&irq, 0, sizeof(irq)); delivered = 0;
   for (word = 0; word < 2; ++word) {
    original[word] = 0x6500000000000000ULL | ((u64)trial << 8) | word;
    replacement[word] = 0x7500000000000000ULL | ((u64)trial << 8) | word;
    callback[word] = returned[word] = 0;
   }
   task_pc = preempt_count(); task_irq = irqs_disabled(); task_usable = irq_fpu_usable();
   preempt_disable(); task_cpu = raw_smp_processor_id();
   if (mode) { kernel_fpu_begin(); load_xmm(original); }
   scope_pc = preempt_count(); scope_soft = softirq_count(); scope_usable = irq_fpu_usable();
   begin = ktime_get_ns();
   hrtimer_start(&timer, ns_to_ktime(500000), HRTIMER_MODE_REL_PINNED_HARD);
   while (!smp_load_acquire(&delivered)) {
    if (ktime_get_ns() - begin > NSEC_PER_SEC) { timeout = 1; break; }
    cpu_relax();
   }
   wait_ns = ktime_get_ns() - begin;
   if (mode) { store_xmm(returned); kernel_fpu_end(); }
   end_usable = irq_fpu_usable();
   context_errors = task_cpu != raw_smp_processor_id(); preempt_enable();
   context_errors += task_pc != preempt_count() || task_irq != irqs_disabled() ||
                     task_usable != irq_fpu_usable();
   hrtimer_cancel(&timer); /* Join before recording or reusing storage. */
   for (word = 0; word < 2; ++word) {
    callback_words += callback[word] == replacement[word];
    outer_old += returned[word] == original[word]; outer_new += returned[word] == replacement[word];
   }
   failures += !!(timeout || context_errors || irq.context_errors || !task_usable || !end_usable ||
                 !irq.hard || !irq.disabled || irq.cpu != task_cpu ||
                 irq.usable != (mode == 0) || scope_usable != (mode == 0) ||
                 irq.action != mode + 1 || callback_words != (mode == 1 ? 0 : 2) ||
                 outer_old != (mode == 1 ? 2 : 0) || outer_new != (mode == 2 ? 2 : 0));
   ++cases;
   pr_info("PX3_FPU_CASE mode=%u trial=%u task_cpu=%u task_pc=%u task_irq=%u task_usable=%u scope_pc=%u scope_soft=%u scope_usable=%u irq_cpu=%u irq_pc=%u irq_soft=%u irq_hard=%u irq_disabled=%u irq_usable=%u irq_action=%u irq_context_errors=%u callback_words=%u outer_old=%u outer_new=%u end_usable=%u context_errors=%u timeout=%u wait_ns=%llu\n",
           mode, trial, task_cpu, task_pc, task_irq, task_usable, scope_pc, scope_soft,
           scope_usable, irq.cpu, irq.pc, irq.soft, irq.hard, irq.disabled, irq.usable, irq.action,
           irq.context_errors, callback_words, outer_old, outer_new, end_usable, context_errors,
           timeout, wait_ns);
  }
 pr_info("PX3_FPU_RESULT trials=%u interrupts=%u allowed_calls=%u guarded_skips=%u deliberate_clobbers=%u failures=%u\n",
         cases, interrupts, allowed_calls, guarded_skips, deliberate_clobbers, failures);
 complete(&done);
 /* Keep the worker alive until init explicitly joins it. */
 while (!kthread_should_stop()) schedule_timeout_interruptible(HZ);
 return 0;
}
static int __init start(void)
{
 int error;
 hrtimer_setup(&timer, tick, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 worker_task = kthread_create(worker, NULL, "px3-fpu-reader");
 if (IS_ERR(worker_task)) return PTR_ERR(worker_task);
 error = set_cpus_allowed_ptr(worker_task, cpumask_of(1));
 if (error) { kthread_stop(worker_task); return error; }
 wake_up_process(worker_task);
 wait_for_completion(&done);
 kthread_stop(worker_task);
 return failures ? -EINVAL : 0;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: hard-interrupt FPU ownership and private SIMD scratch");
