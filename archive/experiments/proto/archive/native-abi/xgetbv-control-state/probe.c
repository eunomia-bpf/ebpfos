// SPDX-License-Identifier: GPL-2.0
/* Native XGETBV control-state prerequisites and recovered exception vectors. */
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
#define AX_SENTINEL 0xdecafbad12345678ULL
#define DX_SENTINEL 0x8765432189abcdefULL
static DECLARE_COMPLETION(done);
static struct hrtimer timer;
static unsigned int delivered, mode, dirty, slot, cases, failures, interrupts, ud_cases, gp_cases, successes, xgetbv1;
static const u32 indexes[4] = {0, 1, 2, 0xffffffff};
static u64 xcr0;
struct observation {
 u64 cr4_before, cr4_test, cr4_installed, cr4_restored, cr4_after, xcr0_after;
 u64 cx_input, ax_after, dx_after, cx_after, armed, returned, elapsed_ns;
 unsigned int fault;
 unsigned int cpu, pc, hard, irq_disabled, pf_disabled, window_irq;
 unsigned int cpu_after, pc_after, hard_after, irq_after, pf_after;
};
static struct observation obs;
static void operate(void)
{
 unsigned long irq_flags;
 u64 begin, ax = AX_SENTINEL, dx = DX_SENTINEL, cx = indexes[slot], installed, restored;
 u64 saved, test;
 unsigned int fault = 0, low, high;
 if (dirty) cx |= 0xdecafbad00000000ULL;
 obs.cx_input = cx;
 obs.cpu = raw_smp_processor_id(); obs.pc = preempt_count(); obs.hard = in_hardirq();
 obs.irq_disabled = irqs_disabled(); obs.pf_disabled = pagefault_disabled();
 local_irq_save(irq_flags); obs.window_irq = irqs_disabled();
 saved = native_read_cr4(); test = mode ? saved & ~X86_CR4_OSXSAVE : saved;
 obs.cr4_before = saved; obs.cr4_test = test;
 begin = ktime_get_ns();
 /* CR4 differs only inside this assembly block. Linux EX_TYPE_FAULT writes
  * the real trap number into RAX, then reaches the local fault marker.
  * The original CR4 is restored before any ordinary C resumes. */
 asm volatile("movq %[test], %%cr4\n\tmovq %%cr4, %[installed]\n\t"
              "pushfq\n\tpopq %[armed]\n\t1: xgetbv\n\tjmp 3f\n\t"
              "2: movl $1, %[fault]\n\t3: pushfq\n\tpopq %[returned]\n\t"
              "movq %[saved], %%cr4\n\tmovq %%cr4, %[restored]\n\t"
              _ASM_EXTABLE_TYPE(1b, 2b, EX_TYPE_FAULT)
              : "+&a"(ax), "+&d"(dx), "+&c"(cx), [fault] "+&r"(fault),
                [installed] "=&r"(installed), [restored] "=&r"(restored),
                [armed] "=m"(obs.armed), [returned] "=m"(obs.returned)
              : [test] "r"(test), [saved] "r"(saved)
              : "memory", "cc");
 obs.elapsed_ns = ktime_get_ns() - begin;
 obs.cr4_installed = installed; obs.cr4_restored = restored;
 obs.ax_after = ax; obs.dx_after = dx; obs.cx_after = cx; obs.fault = fault;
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
  for (mode = 0; mode < 2; ++mode)
  for (dirty = 0; dirty < 2; ++dirty)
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
    value_errors = obs.cr4_installed != obs.cr4_test || obs.cr4_before != obs.cr4_restored ||
                   obs.cr4_after != obs.cr4_before || obs.xcr0_after != xcr0 || obs.cx_after != obs.cx_input;
    if (obs.fault) value_errors += obs.ax_after != (mode ? 6 : 13) || obs.dx_after != DX_SENTINEL;
    else value_errors += mode || slot >= 2 || (slot == 1 && !xgetbv1) || obs.ax_after >> 32 || obs.dx_after >> 32 ||
                         (slot == 0 && ((obs.dx_after << 32) | obs.ax_after) != xcr0);
    value_errors += !!obs.fault != !!(mode || slot >= 2 || (slot == 1 && !xgetbv1));
    flag_errors = obs.armed != obs.returned || (obs.armed & 512);
    failures += !!(timeout || errors || value_errors || flag_errors);
    ud_cases += obs.fault && obs.ax_after == 6; gp_cases += obs.fault && obs.ax_after == 13; successes += !obs.fault; ++cases;
    pr_info("PX3_XGETBV_CASE mode=%u dirty=%u context=%u slot=%u trial=%u task_cpu=%u task_pc=%u cpu=%u pc=%u hard=%u irq_disabled=%u pf_disabled=%u window_irq=%u cpu_after=%u pc_after=%u hard_after=%u irq_after=%u pf_after=%u\n",
            mode, dirty, context, slot, trial, cpu, pc, obs.cpu, obs.pc, obs.hard, obs.irq_disabled, obs.pf_disabled, obs.window_irq,
            obs.cpu_after, obs.pc_after, obs.hard_after, obs.irq_after, obs.pf_after);
    pr_info("PX3_XGETBV_STATE mode=%u dirty=%u context=%u slot=%u trial=%u index=%llu cx_input=%llu ax_sentinel=%llu dx_sentinel=%llu ax_after=%llu dx_after=%llu cx_after=%llu fault=%u\n",
            mode, dirty, context, slot, trial, (u64)indexes[slot], obs.cx_input, AX_SENTINEL, DX_SENTINEL, obs.ax_after, obs.dx_after, obs.cx_after, obs.fault);
    pr_info("PX3_XGETBV_TAIL mode=%u dirty=%u context=%u slot=%u trial=%u cr4_before=%llu cr4_test=%llu cr4_installed=%llu cr4_restored=%llu cr4_after=%llu xcr0_after=%llu armed=%llu returned=%llu value_errors=%u flag_errors=%u elapsed_ns=%llu wait_ns=%llu context_errors=%u timeout=%u\n",
            mode, dirty, context, slot, trial, obs.cr4_before, obs.cr4_test, obs.cr4_installed, obs.cr4_restored, obs.cr4_after, obs.xcr0_after, obs.armed, obs.returned, value_errors, flag_errors, obs.elapsed_ns, wait_ns, errors, timeout);

   }
 complete(&done);
 while (!kthread_should_stop()) schedule_timeout_interruptible(HZ);
 return 0;
}
static int __init start(void)
{
 struct task_struct *task;
 unsigned int a, b, c, d, supported = boot_cpu_has(X86_FEATURE_XSAVE), enabled = !!(native_read_cr4() & X86_CR4_OSXSAVE);
 cpuid_count(1, 0, &a, &b, &c, &d);
 cpuid_count(0xd, 1, &a, &b, &c, &d); xgetbv1 = !!(a & 4);
 if (!supported || !enabled || num_online_cpus() != 4) return -EOPNOTSUPP;
 asm volatile("xgetbv" : "=a"(a), "=d"(d) : "c"(0)); xcr0 = ((u64)d << 32) | a;
 pr_info("PX3_XGETBV_SETUP online_cpus=%u modes=2 dirty_modes=2 slots=4 trials=%u supported=%u enabled=%u xgetbv1=%u xcr0=%llu setup_errors=0\n",
         num_online_cpus(), TRIALS, supported, enabled, xgetbv1, xcr0);
 hrtimer_setup(&timer, tick, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 task = kthread_create(worker, NULL, "px3-xgetbv");
 if (IS_ERR(task)) return PTR_ERR(task);
 kthread_bind(task, 1); wake_up_process(task);
 wait_for_completion(&done); kthread_stop(task);
 pr_info("PX3_XGETBV_RESULT cases=%u interrupts=%u ud_cases=%u gp_cases=%u successes=%u failures=%u\n", cases, interrupts, ud_cases, gp_cases, successes, failures);
 return failures ? -EINVAL : 0;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: XGETBV boot control state, index width and recovered trap numbers");
