// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: zero divisor and quotient overflow share #DE. */
#include <linux/module.h>
#include <linux/kthread.h>
#include <linux/completion.h>
#include <linux/hrtimer.h>
#include <linux/ktime.h>
#include <linux/kdebug.h>
#include <linux/notifier.h>
#include <linux/uaccess.h>
#include <asm/asm.h>
#include <asm/traps.h>
#include <asm/processor-flags.h>

#define TRIALS 32
static struct task_struct *worker_task;
static DECLARE_COMPLETION(done);
static struct hrtimer timer;
static unsigned int delivered, active, kind, failures, interrupts, faults, successes, zero_faults, overflow_faults;
static u64 input_lo, input_hi, divisor;
struct observation {
 u64 output_lo, output_hi, elapsed_ns, frame_lo, frame_hi;
 unsigned int fault, entries, trap, signal, event, saved_irq;
 long error;
 unsigned int cpu, pc, hard, irq_disabled, pf_disabled;
 unsigned int cpu_after, pc_after, hard_after, irq_after, pf_after;
 unsigned int exception_cpu, exception_pc, exception_hard, exception_irq;
};
static struct observation obs;
static int observe_divide(struct notifier_block *nb, unsigned long event, void *data)
{
 struct die_args *args = data;
 if (!READ_ONCE(active) || raw_smp_processor_id() != 1 || event != DIE_TRAP || args->trapnr != X86_TRAP_DE)
  return NOTIFY_DONE;
 ++obs.entries; obs.trap = args->trapnr; obs.signal = args->signr;
 obs.event = event; obs.error = args->err;
 obs.frame_lo = args->regs->ax; obs.frame_hi = args->regs->dx;
 obs.saved_irq = !!(args->regs->flags & X86_EFLAGS_IF);
 obs.exception_cpu = raw_smp_processor_id(); obs.exception_pc = preempt_count();
 obs.exception_hard = in_hardirq(); obs.exception_irq = irqs_disabled();
 /* Observe only; do not stop the chain or handle/alter the exception. */
 return NOTIFY_DONE;
}
static struct notifier_block observer = { .notifier_call = observe_divide };
static void operate(void)
{
 unsigned int fault = 0;
 u64 lo = input_lo, hi = input_hi, begin;
 obs.cpu = raw_smp_processor_id(); obs.pc = preempt_count(); obs.hard = in_hardirq();
 obs.irq_disabled = irqs_disabled(); obs.pf_disabled = pagefault_disabled();
 begin = ktime_get_ns(); WRITE_ONCE(active, 1);
 if (kind) {
  asm volatile("1: idivq %[divisor]\n\tjmp 3f\n"
               "2: movl $1, %[fault]\n3:\n" _ASM_EXTABLE(1b, 2b)
               : "+&a"(lo), "+&d"(hi), [fault] "+&r"(fault)
               : [divisor] "r"(divisor) : "memory", "cc");
 } else {
  asm volatile("1: divq %[divisor]\n\tjmp 3f\n"
               "2: movl $1, %[fault]\n3:\n" _ASM_EXTABLE(1b, 2b)
               : "+&a"(lo), "+&d"(hi), [fault] "+&r"(fault)
               : [divisor] "r"(divisor) : "memory", "cc");
 }
 WRITE_ONCE(active, 0); obs.elapsed_ns = ktime_get_ns() - begin;
 obs.output_lo = lo; obs.output_hi = hi; obs.fault = fault;
 obs.cpu_after = raw_smp_processor_id(); obs.pc_after = preempt_count();
 obs.hard_after = in_hardirq(); obs.irq_after = irqs_disabled(); obs.pf_after = pagefault_disabled();
}
static enum hrtimer_restart tick(struct hrtimer *unused)
{
 operate(); ++interrupts; smp_store_release(&delivered, 1);
 return HRTIMER_NORESTART;
}
static void prepare(unsigned int mode, unsigned int trial, u64 *quotient, u64 *remainder, unsigned int *fault)
{
 u64 magnitude = 100 + trial;
 input_lo = 0; input_hi = 0; divisor = 7; *fault = 0; *quotient = 0; *remainder = 0;
 if (!kind) {
  switch (mode) {
  case 0: input_lo = magnitude; *quotient = magnitude / 7; *remainder = magnitude % 7; break;
  case 1: input_hi = 1; divisor = 2; *quotient = 1ULL << 63; break;
  case 2: input_lo = magnitude; divisor = 0; *fault = 1; break;
  case 3: input_hi = 1; divisor = 1; *fault = 1; break;
  case 4: input_hi = 5; input_lo = 7; divisor = 5; *fault = 1; break;
  case 5: break; /* Successful zero quotient/remainder. */
  }
 } else {
  switch (mode) {
  case 0:
   input_hi = ~0ULL; input_lo = -(s64)magnitude;
   *quotient = -((s64)magnitude / 7); *remainder = -((s64)magnitude % 7); break;
  case 1: input_hi = ~0ULL; input_lo = 1ULL << 63; divisor = ~0ULL; *fault = 1; break;
  case 2: input_lo = magnitude; divisor = 0; *fault = 1; break;
  case 3: input_lo = 1ULL << 63; divisor = 1; *fault = 1; break;
  case 4: input_hi = ~0ULL; input_lo = 1ULL << 63; divisor = 1; *quotient = input_lo; break;
  case 5: divisor = (u64)-7; break;
  }
 }
 if (*fault) { *quotient = input_lo; *remainder = input_hi; }
}
static int worker(void *unused)
{
 unsigned int context, mode, trial, cases = 0;
 pr_info("PX3_DIV_SETUP online_cpus=%u forms=2 modes=6 trials=%u\n", num_online_cpus(), TRIALS);
 for (context = 0; context < 2; ++context)
  for (kind = 0; kind < 2; ++kind)
   for (mode = 0; mode < 6; ++mode)
    for (trial = 0; trial < TRIALS; ++trial) {
     unsigned int original_pc = preempt_count(), original_irq = irqs_disabled();
     unsigned int original_pf = pagefault_disabled(), cpu, pc, timeout = 0, errors, expected_fault;
     u64 expected_lo, expected_hi, begin, wait_ns = 0;
     memset(&obs, 0, sizeof(obs)); delivered = 0;
     prepare(mode, trial, &expected_lo, &expected_hi, &expected_fault);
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
     failures += !!(timeout || errors || obs.fault != expected_fault || obs.output_lo != expected_lo ||
                   obs.output_hi != expected_hi || obs.entries != expected_fault || (expected_fault &&
                   (obs.trap != X86_TRAP_DE || obs.error || obs.event != DIE_TRAP || obs.signal != SIGFPE ||
                    obs.frame_lo != input_lo || obs.frame_hi != input_hi || obs.exception_cpu != cpu ||
                    obs.exception_hard != obs.hard || !obs.exception_irq || obs.saved_irq == obs.irq_disabled)));
     faults += obs.fault; successes += !obs.fault;
     zero_faults += obs.fault && !divisor; overflow_faults += obs.fault && !!divisor; ++cases;
     pr_info("PX3_DIV_CASE context=%u kind=%u mode=%u trial=%u task_cpu=%u task_pc=%u cpu=%u pc=%u hard=%u irq_disabled=%u pf_disabled=%u cpu_after=%u pc_after=%u hard_after=%u irq_after=%u pf_after=%u input_lo=%llu input_hi=%llu divisor=%llu output_lo=%llu output_hi=%llu fault=%u entries=%u trap=%u error=%ld event=%u signal=%u frame_lo=%llu frame_hi=%llu saved_irq=%u exception_cpu=%u exception_pc=%u exception_hard=%u exception_irq=%u elapsed_ns=%llu wait_ns=%llu context_errors=%u timeout=%u\n",
             context, kind, mode, trial, cpu, pc, obs.cpu, obs.pc, obs.hard, obs.irq_disabled, obs.pf_disabled,
             obs.cpu_after, obs.pc_after, obs.hard_after, obs.irq_after, obs.pf_after, input_lo, input_hi, divisor,
             obs.output_lo, obs.output_hi, obs.fault, obs.entries, obs.trap, obs.error, obs.event, obs.signal,
             obs.frame_lo, obs.frame_hi, obs.saved_irq, obs.exception_cpu, obs.exception_pc,
             obs.exception_hard, obs.exception_irq, obs.elapsed_ns, wait_ns, errors, timeout);
     if (failures) goto finish;
    }
finish:
 pr_info("PX3_DIV_RESULT cases=%u interrupts=%u faults=%u successes=%u zero_faults=%u overflow_faults=%u failures=%u\n",
         cases, interrupts, faults, successes, zero_faults, overflow_faults, failures);
 complete(&done);
 while (!kthread_should_stop()) schedule_timeout_interruptible(HZ);
 return 0;
}
static int __init start(void)
{
 int error = register_die_notifier(&observer);
 if (error) return error;
 hrtimer_setup(&timer, tick, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 worker_task = kthread_create(worker, NULL, "px3-divide");
 if (IS_ERR(worker_task)) { error = PTR_ERR(worker_task); goto unregister; }
 kthread_bind(worker_task, 1);
 wake_up_process(worker_task); wait_for_completion(&done); kthread_stop(worker_task);
 error = failures ? -EINVAL : 0;
unregister:
 unregister_die_notifier(&observer); /* The atomic chain unregister waits for RCU readers. */
 return error;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: DIV/IDIV zero and overflow exceptions and recovered register state");
