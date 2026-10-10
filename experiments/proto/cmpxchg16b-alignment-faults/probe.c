// SPDX-License-Identifier: GPL-2.0
/* Native control: instruction alignment and recoverable faults are separate from comparison failure. */
#include <linux/module.h>
#include <linux/kthread.h>
#include <linux/completion.h>
#include <linux/hrtimer.h>
#include <linux/ktime.h>
#include <linux/uaccess.h>
#include <asm/asm.h>
#include <asm/cpufeature.h>

#define TRIALS 64
#define GUARD 0xa5a5a5a5a5a5a5a5ULL
static struct task_struct *worker_task;
static DECLARE_COMPLETION(done);
static struct hrtimer timer;
static unsigned int delivered, failures, interrupts, faults, exchanges, mismatches;
static u64 area[8] __aligned(16);
static u64 *operand;
static u64 old_lo, old_hi, input_lo, input_hi, new_lo, new_hi;
struct observation {
 u64 output_lo, output_hi, memory_lo, memory_hi, elapsed_ns;
 unsigned int cpu, pc, hard, irq_disabled, pf_disabled;
 unsigned int cpu_after, pc_after, hard_after, irq_after, pf_after;
 unsigned int fault, success, guards;
};
static struct observation obs;
static void operate(void)
{
 u64 lo = input_lo, hi = input_hi, begin;
 unsigned int fault = 0, word;
 u8 success;
 obs.cpu = raw_smp_processor_id(); obs.pc = preempt_count(); obs.hard = in_hardirq();
 obs.irq_disabled = irqs_disabled(); obs.pf_disabled = pagefault_disabled();
 begin = ktime_get_ns();
 /* Default Linux exception fixup only redirects IP; this stub sets explicit status.
  * The two expected-value registers remain initialized on the fault path. */
 asm volatile("1: lock cmpxchg16b %[mem]\n\t"
              "setz %[success]\n\tjmp 3f\n"
              "2: movl $1, %[fault]\n\tmovb $0, %[success]\n"
              "3:\n"
              _ASM_EXTABLE(1b, 2b)
              : [mem] "+m"(*(u64 (*)[2])operand), "+a"(lo), "+d"(hi),
                [success] "=&q"(success), [fault] "+&r"(fault)
              : "b"(new_lo), "c"(new_hi) : "memory", "cc");
 obs.elapsed_ns = ktime_get_ns() - begin;
 obs.output_lo = lo; obs.output_hi = hi; obs.fault = fault; obs.success = success;
 obs.memory_lo = READ_ONCE(operand[0]); obs.memory_hi = READ_ONCE(operand[1]);
 for (word = 0; word < ARRAY_SIZE(area); ++word)
  if (&area[word] != operand && &area[word] != operand + 1)
   obs.guards += READ_ONCE(area[word]) != GUARD;
 obs.cpu_after = raw_smp_processor_id(); obs.pc_after = preempt_count();
 obs.hard_after = in_hardirq(); obs.irq_after = irqs_disabled(); obs.pf_after = pagefault_disabled();
}
static enum hrtimer_restart tick(struct hrtimer *unused)
{
 operate(); ++interrupts;
 smp_store_release(&delivered, 1);
 return HRTIMER_NORESTART;
}
static int worker(void *unused)
{
 unsigned int context, mode, trial, cases = 0;
 pr_info("PX3_CX16_SETUP online_cpus=%u cx16=%u\n", num_online_cpus(), boot_cpu_has(X86_FEATURE_CX16));
 for (context = 0; context < 2; ++context)
  for (mode = 0; mode < 4; ++mode)
   for (trial = 0; trial < TRIALS; ++trial) {
    unsigned int original_pc = preempt_count(), original_irq = irqs_disabled();
    unsigned int original_pf = pagefault_disabled(), cpu, pc, timeout = 0, errors, word;
    unsigned int expected_fault = mode >= 2, expected_success = mode == 0;
    u64 begin, wait_ns = 0, expected_lo, expected_hi;
    memset(&obs, 0, sizeof(obs)); delivered = 0;
    for (word = 0; word < ARRAY_SIZE(area); ++word) area[word] = GUARD;
    operand = &area[mode >= 2 ? 3 : 2];
    old_lo = 0x6500000000000000ULL + trial;
    old_hi = 0x6600000000000000ULL + trial;
    new_lo = 0x7500000000000000ULL + trial;
    new_hi = 0x7600000000000000ULL + trial;
    input_lo = old_lo ^ (mode & 1); input_hi = old_hi ^ (mode & 1);
    operand[0] = old_lo; operand[1] = old_hi;
    preempt_disable(); cpu = raw_smp_processor_id(); pc = preempt_count();
    if (context) {
     begin = ktime_get_ns();
     hrtimer_start(&timer, ns_to_ktime(500000), HRTIMER_MODE_REL_PINNED_HARD);
     while (!smp_load_acquire(&delivered) && ktime_get_ns() - begin < 1000000000ULL) cpu_relax();
     wait_ns = ktime_get_ns() - begin; timeout = !smp_load_acquire(&delivered);
    } else operate();
    errors = cpu != raw_smp_processor_id() || pc != preempt_count() || irqs_disabled() != original_irq;
    preempt_enable();
    if (context) hrtimer_cancel(&timer); /* Join before reading/reusing callback storage. */
    errors += preempt_count() != original_pc || irqs_disabled() != original_irq || pagefault_disabled() != original_pf;
    errors += obs.cpu != cpu || obs.cpu_after != obs.cpu || obs.pc_after != obs.pc ||
              obs.hard_after != obs.hard || obs.irq_after != obs.irq_disabled || obs.pf_after != obs.pf_disabled;
    errors += context ? (!obs.hard || !obs.irq_disabled) : (obs.hard || obs.irq_disabled != original_irq || obs.pc != pc);
    expected_lo = expected_fault ? input_lo : old_lo;
    expected_hi = expected_fault ? input_hi : old_hi;
    failures += !!(timeout || errors || obs.guards || obs.fault != expected_fault ||
                  obs.success != expected_success || obs.output_lo != expected_lo || obs.output_hi != expected_hi ||
                  obs.memory_lo != (expected_success ? new_lo : old_lo) ||
                  obs.memory_hi != (expected_success ? new_hi : old_hi));
    faults += obs.fault; exchanges += !obs.fault && obs.success; mismatches += !obs.fault && !obs.success;
    ++cases;
    pr_info("PX3_CX16_CASE context=%u mode=%u trial=%u offset=%lu alignment=%lu task_cpu=%u task_pc=%u cpu=%u pc=%u hard=%u irq_disabled=%u pf_disabled=%u cpu_after=%u pc_after=%u hard_after=%u irq_after=%u pf_after=%u old_lo=%llu old_hi=%llu input_lo=%llu input_hi=%llu output_lo=%llu output_hi=%llu new_lo=%llu new_hi=%llu memory_lo=%llu memory_hi=%llu fault=%u success=%u guards=%u elapsed_ns=%llu wait_ns=%llu context_errors=%u timeout=%u\n",
            context, mode, trial, (unsigned long)((u8 *)operand - (u8 *)area), (unsigned long)operand & 15,
            cpu, pc, obs.cpu, obs.pc, obs.hard, obs.irq_disabled, obs.pf_disabled, obs.cpu_after, obs.pc_after,
            obs.hard_after, obs.irq_after, obs.pf_after, old_lo, old_hi, input_lo, input_hi, obs.output_lo,
            obs.output_hi, new_lo, new_hi, obs.memory_lo, obs.memory_hi, obs.fault, obs.success, obs.guards,
            obs.elapsed_ns, wait_ns, errors, timeout);
    if (failures) goto finish;
   }
finish:
 pr_info("PX3_CX16_RESULT cases=%u interrupts=%u faults=%u exchanges=%u mismatches=%u failures=%u\n",
         cases, interrupts, faults, exchanges, mismatches, failures);
 complete(&done);
 while (!kthread_should_stop()) schedule_timeout_interruptible(HZ);
 return 0;
}
static int __init start(void)
{
 int error;
 if (!boot_cpu_has(X86_FEATURE_CX16)) return -EOPNOTSUPP;
 hrtimer_setup(&timer, tick, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 worker_task = kthread_create(worker, NULL, "px3-cx16");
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
MODULE_DESCRIPTION("Prototype: CMPXCHG16B alignment faults versus comparison failure");
