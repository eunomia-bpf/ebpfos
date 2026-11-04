// SPDX-License-Identifier: GPL-2.0
/* Native safe WRMSR operand halves and TSC_AUX guest-vendor behavior. */
#include <linux/module.h>
#include <linux/kthread.h>
#include <linux/completion.h>
#include <linux/hrtimer.h>
#include <linux/ktime.h>
#include <linux/uaccess.h>
#include <asm/cpufeature.h>
#include <asm/msr.h>
#include <asm/asm.h>
#include <asm/extable.h>

#define TRIALS 8
#define BASELINE 0x12345678ULL
static DECLARE_COMPLETION(done);
static struct hrtimer timer;
static unsigned int delivered, mode, slot, cases, failures, interrupts, faults, truncated;
static const u64 inputs[4] = {0x89abcdefULL, 0xffffffffULL, 0x189abcdefULL, 0xffffffff89abcdefULL};
struct observation {
 u64 saved, ax_input, dx_input, ax_after, dx_after, observed, msr_after, armed, returned, elapsed_ns;
 s64 status;
 u32 low, high;
 unsigned int cpu, pc, hard, irq_disabled, pf_disabled, window_irq;
 unsigned int cpu_after, pc_after, hard_after, irq_after, pf_after;
};
static struct observation obs;
static void operate(void)
{
 unsigned long irq_flags;
 u64 begin, ax = (u32)inputs[slot], dx = inputs[slot] >> 32;
 u32 original;
 long status = 0;
 if (mode) { ax |= 0xdecafbad00000000ULL; dx |= 0x8765432100000000ULL; }
 obs.ax_input = ax; obs.dx_input = dx;
 obs.cpu = raw_smp_processor_id(); obs.pc = preempt_count(); obs.hard = in_hardirq();
 obs.irq_disabled = irqs_disabled(); obs.pf_disabled = pagefault_disabled();
 local_irq_save(irq_flags); obs.window_irq = irqs_disabled();
 rdmsrl(MSR_TSC_AUX, obs.saved); original = obs.saved;
 begin = ktime_get_ns();
 /* No C executes while the label differs from its original value. The safe
  * Linux fixup supplies -EIO without replacing the attempted data registers. */
 asm volatile("movl %[baseline], %%eax\n\txorl %%edx, %%edx\n\tmovl %[msr], %%ecx\n\twrmsr\n\t"
              "movq %[ax_input], %%rax\n\tmovq %[dx_input], %%rdx\n\t"
              "pushfq\n\tpopq %[armed]\n\t1: wrmsr\n\t2: pushfq\n\tpopq %[returned]\n\t"
              "movq %%rax, %[ax_after]\n\tmovq %%rdx, %[dx_after]\n\trdmsr\n\t"
              "movl %%eax, %[low]\n\tmovl %%edx, %[high]\n\t"
              "movl %[original], %%eax\n\txorl %%edx, %%edx\n\tmovl %[msr], %%ecx\n\twrmsr\n\t"
              _ASM_EXTABLE_TYPE_REG(1b, 2b, EX_TYPE_WRMSR_SAFE, %[status])
              : [status] "+&r"(status), [ax_after] "=m"(obs.ax_after), [dx_after] "=m"(obs.dx_after),
                [low] "=m"(obs.low), [high] "=m"(obs.high), [armed] "=m"(obs.armed), [returned] "=m"(obs.returned)
              : [ax_input] "r"(ax), [dx_input] "r"(dx), [original] "r"(original),
                [msr] "i"(MSR_TSC_AUX), [baseline] "i"(BASELINE)
              : "rax", "rdx", "rcx", "memory", "cc");
 obs.elapsed_ns = ktime_get_ns() - begin;
 obs.status = status; obs.observed = ((u64)obs.high << 32) | obs.low;
 rdmsrl(MSR_TSC_AUX, obs.msr_after);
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
 unsigned int context, trial;
 for (context = 0; context < 2; ++context)
  for (mode = 0; mode < 2; ++mode)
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
    value_errors = (obs.status != 0 && obs.status != -EIO) || obs.ax_after != obs.ax_input || obs.dx_after != obs.dx_input ||
                   obs.observed != (obs.status ? BASELINE : (u32)inputs[slot]) || obs.msr_after != obs.saved;
    flag_errors = obs.armed != obs.returned || (obs.armed & 512);
    failures += !!(timeout || errors || value_errors || flag_errors); faults += obs.status != 0;
    truncated += obs.status == 0 && obs.observed != inputs[slot]; ++cases;
    pr_info("PX3_WRMSR_CASE mode=%u context=%u slot=%u trial=%u task_cpu=%u task_pc=%u cpu=%u pc=%u hard=%u irq_disabled=%u pf_disabled=%u window_irq=%u cpu_after=%u pc_after=%u hard_after=%u irq_after=%u pf_after=%u\n",
            mode, context, slot, trial, cpu, pc, obs.cpu, obs.pc, obs.hard, obs.irq_disabled, obs.pf_disabled, obs.window_irq,
            obs.cpu_after, obs.pc_after, obs.hard_after, obs.irq_after, obs.pf_after);
    pr_info("PX3_WRMSR_STATE mode=%u context=%u slot=%u trial=%u input=%llu baseline=%llu saved=%llu ax_input=%llu dx_input=%llu ax_after=%llu dx_after=%llu observed=%llu msr_after=%llu status=%lld\n",
            mode, context, slot, trial, inputs[slot], BASELINE, obs.saved, obs.ax_input, obs.dx_input, obs.ax_after, obs.dx_after, obs.observed, obs.msr_after, obs.status);
    pr_info("PX3_WRMSR_TAIL mode=%u context=%u slot=%u trial=%u armed=%llu returned=%llu fault=%u truncated=%u value_errors=%u flag_errors=%u elapsed_ns=%llu wait_ns=%llu context_errors=%u timeout=%u\n",
            mode, context, slot, trial, obs.armed, obs.returned, obs.status != 0, obs.status == 0 && obs.observed != inputs[slot], value_errors, flag_errors, obs.elapsed_ns, wait_ns, errors, timeout);

   }
 complete(&done);
 while (!kthread_should_stop()) schedule_timeout_interruptible(HZ);
 return 0;
}
static int __init start(void)
{
 struct task_struct *task;
 unsigned int supported = boot_cpu_has(X86_FEATURE_RDTSCP) || boot_cpu_has(X86_FEATURE_RDPID);
 pr_info("PX3_WRMSR_SETUP online_cpus=%u modes=2 slots=4 trials=%u supported=%u setup_errors=%u\n",
         num_online_cpus(), TRIALS, supported, !supported || num_online_cpus() != 4);
 if (!supported || num_online_cpus() != 4) return -EOPNOTSUPP;
 hrtimer_setup(&timer, tick, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 task = kthread_create(worker, NULL, "px3-wrmsr");
 if (IS_ERR(task)) return PTR_ERR(task);
 kthread_bind(task, 1); wake_up_process(task);
 wait_for_completion(&done); kthread_stop(task);
 pr_info("PX3_WRMSR_RESULT cases=%u interrupts=%u faults=%u truncated=%u failures=%u\n", cases, interrupts, faults, truncated, failures);
 return failures ? -EINVAL : 0;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: safe WRMSR operand halves and TSC_AUX vendor semantics");
