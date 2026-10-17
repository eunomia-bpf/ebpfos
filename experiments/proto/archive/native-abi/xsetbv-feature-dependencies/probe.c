// SPDX-License-Identifier: GPL-2.0
/* Native XSETBV feature dependencies and read/write index asymmetry. */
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
static DECLARE_COMPLETION(done);
static struct hrtimer timer;
static unsigned int delivered, dirty, slot, cases, failures, interrupts, gp_cases, successes, xgetbv1;
static const u32 indexes[7] = {0, 0, 0, 0, 0, 0, 1};
static u64 values[7], xcr0, supported_mask, index1_read;
struct observation {
 u64 cr4_before, cr4_after, saved, observed, restored, xcr0_after;
 u64 ax_input, dx_input, cx_input, ax_after, dx_after, cx_after, armed, returned, elapsed_ns;
 u32 observed_low, observed_high, restored_low, restored_high;
 unsigned int fault;
 unsigned int cpu, pc, hard, irq_disabled, pf_disabled, window_irq;
 unsigned int cpu_after, pc_after, hard_after, irq_after, pf_after;
};
static struct observation obs;
static void operate(void)
{
 unsigned long irq_flags;
 u64 begin, ax = (u32)values[slot], dx = values[slot] >> 32, cx = indexes[slot];
 unsigned int fault = 0, low, high;
 if (dirty) { ax |= 0xdecafbad00000000ULL; dx |= 0x8765432100000000ULL; cx |= 0xdeadbeef00000000ULL; }
 obs.ax_input = ax; obs.dx_input = dx; obs.cx_input = cx;
 obs.cpu = raw_smp_processor_id(); obs.pc = preempt_count(); obs.hard = in_hardirq();
 obs.irq_disabled = irqs_disabled(); obs.pf_disabled = pagefault_disabled();
 local_irq_save(irq_flags); obs.window_irq = irqs_disabled();
 obs.cr4_before = native_read_cr4();
 asm volatile("xgetbv" : "=a"(low), "=d"(high) : "c"(0));
 obs.saved = ((u64)high << 32) | low;
 begin = ktime_get_ns();
 /* XCR0 differs only inside this assembly block. The native Linux fault
  * handler supplies the trap number in RAX. Capture attempted registers
  * before the observer reads; restore the full original mask before C. */
 asm volatile("movq %[ax_input], %%rax\n\tmovq %[dx_input], %%rdx\n\tmovq %[cx_input], %%rcx\n\t"
              "pushfq\n\tpopq %[armed]\n\t1: xsetbv\n\tjmp 3f\n\t"
              "2: movl $1, %[fault]\n\t3: pushfq\n\tpopq %[returned]\n\t"
              "movq %%rax, %[ax_after]\n\tmovq %%rdx, %[dx_after]\n\tmovq %%rcx, %[cx_after]\n\t"
              "xorl %%ecx, %%ecx\n\txgetbv\n\tmovl %%eax, %[observed_low]\n\tmovl %%edx, %[observed_high]\n\t"
              "movl %[original_low], %%eax\n\tmovl %[original_high], %%edx\n\txsetbv\n\txgetbv\n\t"
              "movl %%eax, %[restored_low]\n\tmovl %%edx, %[restored_high]\n\t"
              _ASM_EXTABLE_TYPE(1b, 2b, EX_TYPE_FAULT)
              : [fault] "+&r"(fault), [ax_after] "=m"(obs.ax_after), [dx_after] "=m"(obs.dx_after), [cx_after] "=m"(obs.cx_after),
                [observed_low] "=m"(obs.observed_low), [observed_high] "=m"(obs.observed_high),
                [restored_low] "=m"(obs.restored_low), [restored_high] "=m"(obs.restored_high),
                [armed] "=m"(obs.armed), [returned] "=m"(obs.returned)
              : [ax_input] "r"(ax), [dx_input] "r"(dx), [cx_input] "r"(cx),
                [original_low] "r"(low), [original_high] "r"(high)
              : "rax", "rdx", "rcx", "memory", "cc");
 obs.elapsed_ns = ktime_get_ns() - begin;
 obs.fault = fault;
 obs.observed = ((u64)obs.observed_high << 32) | obs.observed_low;
 obs.restored = ((u64)obs.restored_high << 32) | obs.restored_low;
 obs.cr4_after = native_read_cr4();
 asm volatile("xgetbv" : "=a"(low), "=d"(high) : "c"(0));
 obs.xcr0_after = ((u64)high << 32) | low;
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
  for (dirty = 0; dirty < 2; ++dirty)
   for (slot = 0; slot < 7; ++slot)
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
    value_errors = obs.cr4_after != obs.cr4_before || obs.saved != xcr0 || obs.restored != obs.saved ||
                   obs.xcr0_after != obs.saved || obs.cx_after != obs.cx_input || obs.dx_after != obs.dx_input;
    value_errors += obs.fault != (slot >= 3);
    value_errors += obs.observed != (obs.fault ? obs.saved : values[slot]);
    value_errors += obs.ax_after != (obs.fault ? 13 : obs.ax_input);
    flag_errors = obs.armed != obs.returned || (obs.armed & 512);
    failures += !!(timeout || errors || value_errors || flag_errors);
    gp_cases += obs.fault && obs.ax_after == 13; successes += !obs.fault; ++cases;
    pr_info("PX3_XSETBV_CASE dirty=%u context=%u slot=%u trial=%u task_cpu=%u task_pc=%u cpu=%u pc=%u hard=%u irq_disabled=%u pf_disabled=%u window_irq=%u cpu_after=%u pc_after=%u hard_after=%u irq_after=%u pf_after=%u\n",
            dirty, context, slot, trial, cpu, pc, obs.cpu, obs.pc, obs.hard, obs.irq_disabled, obs.pf_disabled, obs.window_irq,
            obs.cpu_after, obs.pc_after, obs.hard_after, obs.irq_after, obs.pf_after);
    pr_info("PX3_XSETBV_STATE dirty=%u context=%u slot=%u trial=%u index=%llu value=%llu ax_input=%llu dx_input=%llu cx_input=%llu ax_after=%llu dx_after=%llu cx_after=%llu fault=%u\n",
            dirty, context, slot, trial, (u64)indexes[slot], values[slot], obs.ax_input, obs.dx_input, obs.cx_input, obs.ax_after, obs.dx_after, obs.cx_after, obs.fault);
    pr_info("PX3_XSETBV_TAIL dirty=%u context=%u slot=%u trial=%u saved=%llu observed=%llu restored=%llu xcr0_after=%llu cr4_before=%llu cr4_after=%llu armed=%llu returned=%llu value_errors=%u flag_errors=%u elapsed_ns=%llu wait_ns=%llu context_errors=%u timeout=%u\n",
            dirty, context, slot, trial, obs.saved, obs.observed, obs.restored, obs.xcr0_after, obs.cr4_before, obs.cr4_after, obs.armed, obs.returned, value_errors, flag_errors, obs.elapsed_ns, wait_ns, errors, timeout);

   }
 complete(&done);
 while (!kthread_should_stop()) schedule_timeout_interruptible(HZ);
 return 0;
}
static int __init start(void)
{
 struct task_struct *task;
 unsigned int a, b, c, d, supported = boot_cpu_has(X86_FEATURE_XSAVE), enabled = !!(native_read_cr4() & X86_CR4_OSXSAVE);
 cpuid_count(0xd, 0, &a, &b, &c, &d); supported_mask = ((u64)d << 32) | a;
 cpuid_count(0xd, 1, &a, &b, &c, &d); xgetbv1 = !!(a & 4);
 if (!supported || !enabled || num_online_cpus() != 4) return -EOPNOTSUPP;
 asm volatile("xgetbv" : "=a"(a), "=d"(d) : "c"(0)); xcr0 = ((u64)d << 32) | a;
 if (xgetbv1) { asm volatile("xgetbv" : "=a"(a), "=d"(d) : "c"(1)); index1_read = ((u64)d << 32) | a; }
 values[0] = xcr0; values[1] = 1; values[2] = 3; values[3] = 0; values[4] = 5;
 values[5] = xcr0 | (1ULL << 63); values[6] = xcr0;
 pr_info("PX3_XSETBV_SETUP online_cpus=%u dirty_modes=2 slots=7 trials=%u supported=%u enabled=%u supported_mask=%llu xgetbv1=%u index1_read=%llu xcr0=%llu setup_errors=0\n",
         num_online_cpus(), TRIALS, supported, enabled, supported_mask, xgetbv1, index1_read, xcr0);
 hrtimer_setup(&timer, tick, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 task = kthread_create(worker, NULL, "px3-xsetbv");
 if (IS_ERR(task)) return PTR_ERR(task);
 kthread_bind(task, 1); wake_up_process(task);
 wait_for_completion(&done); kthread_stop(task);
 pr_info("PX3_XSETBV_RESULT cases=%u interrupts=%u gp_cases=%u successes=%u failures=%u\n", cases, interrupts, gp_cases, successes, failures);
 return failures ? -EINVAL : 0;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: XSETBV feature dependencies and read/write index asymmetry");
