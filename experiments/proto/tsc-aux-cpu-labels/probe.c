// SPDX-License-Identifier: GPL-2.0
/* Native TSC_AUX labels: restore the real value before returning to C. */
#include <linux/module.h>
#include <linux/kthread.h>
#include <linux/completion.h>
#include <linux/hrtimer.h>
#include <linux/ktime.h>
#include <linux/uaccess.h>
#include <asm/cpufeature.h>
#include <asm/msr.h>

#define TRIALS 8
#define SENTINEL 0xdecafbad12345678ULL
static DECLARE_COMPLETION(done);
static struct hrtimer timer;
static unsigned int delivered, target_cpu, slot, cases, failures, interrupts, mismatches, outside;
static const u32 labels[4] = {0, 1, 0x12345678, 0xffffffff};
struct observation {
 u64 saved, original_pid, pid, ax, dx, cx, restored_pid, msr_after, armed, returned, elapsed_ns;
 unsigned int cpu, pc, hard, irq_disabled, pf_disabled, window_irq;
 unsigned int cpu_after, pc_after, hard_after, irq_after, pf_after;
};
static struct observation obs;
static void operate(void)
{
 unsigned long irq_flags;
 u64 pid = SENTINEL, restored_pid, begin;
 u32 original, label = labels[slot];
 obs.cpu = raw_smp_processor_id(); obs.pc = preempt_count(); obs.hard = in_hardirq();
 obs.irq_disabled = irqs_disabled(); obs.pf_disabled = pagefault_disabled();
 local_irq_save(irq_flags); obs.window_irq = irqs_disabled();
 rdmsrl(MSR_TSC_AUX, obs.saved); original = obs.saved;
 asm volatile("rdpid %0" : "=r"(obs.original_pid));
 begin = ktime_get_ns();
 /* No C executes between label installation and restoration. RDTSCP full
  * parent registers are sampled before WRMSR reuses EAX/EDX/ECX. */
 asm volatile("movl %[label], %%eax\n\txorl %%edx, %%edx\n\tmovl %[msr], %%ecx\n\twrmsr\n\t"
              "movabsq %[sentinel], %%rax\n\tmovabsq %[sentinel], %%rdx\n\tmovabsq %[sentinel], %%rcx\n\t"
              "pushfq\n\tpopq %[armed]\n\trdpid %[pid]\n\trdtscp\n\t"
              "movq %%rax, %[ax]\n\tmovq %%rdx, %[dx]\n\tmovq %%rcx, %[cx]\n\t"
              "pushfq\n\tpopq %[returned]\n\t"
              "movl %[original], %%eax\n\txorl %%edx, %%edx\n\tmovl %[msr], %%ecx\n\twrmsr\n\t"
              "rdpid %[restored]\n\t"
              : [pid] "+&r"(pid), [restored] "=&r"(restored_pid),
                [ax] "=m"(obs.ax), [dx] "=m"(obs.dx), [cx] "=m"(obs.cx),
                [armed] "=m"(obs.armed), [returned] "=m"(obs.returned)
              : [label] "r"(label), [original] "r"(original), [msr] "i"(MSR_TSC_AUX), [sentinel] "i"(SENTINEL)
              : "rax", "rdx", "rcx", "memory", "cc");
 obs.elapsed_ns = ktime_get_ns() - begin;
 obs.pid = pid; obs.restored_pid = restored_pid;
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
  for (slot = 0; slot < 4; ++slot)
   for (trial = 0; trial < TRIALS; ++trial) {
    unsigned int original_pc = preempt_count(), original_irq = irqs_disabled(), original_pf = pagefault_disabled();
    unsigned int cpu, pc, timeout = 0, errors, value_errors, flag_errors, mismatch, out;
    u64 begin, wait_ns = 0;
    memset(&obs, 0, sizeof(obs)); delivered = 0;
    preempt_disable(); cpu = raw_smp_processor_id(); pc = preempt_count();
    if (context) {
     begin = ktime_get_ns();
     hrtimer_start(&timer, ns_to_ktime(500000), HRTIMER_MODE_REL_PINNED_HARD);
     while (!smp_load_acquire(&delivered) && ktime_get_ns() - begin < 1000000000ULL) cpu_relax();
     wait_ns = ktime_get_ns() - begin; timeout = !smp_load_acquire(&delivered);
    } else operate();
    errors = cpu != target_cpu || cpu != raw_smp_processor_id() || pc != preempt_count() || irqs_disabled() != original_irq;
    preempt_enable();
    if (context) hrtimer_cancel(&timer);
    errors += preempt_count() != original_pc || irqs_disabled() != original_irq || pagefault_disabled() != original_pf;
    errors += obs.cpu != cpu || obs.cpu_after != obs.cpu || obs.pc_after != obs.pc ||
              obs.hard_after != obs.hard || obs.irq_after != obs.irq_disabled || obs.pf_after != obs.pf_disabled || !obs.window_irq;
    errors += context ? (!obs.hard || !obs.irq_disabled) : (obs.hard || obs.irq_disabled != original_irq || obs.pc != pc);
    value_errors = obs.pid != labels[slot] || obs.cx != labels[slot] || obs.ax >> 32 || obs.dx >> 32 ||
                   obs.original_pid != obs.saved || obs.restored_pid != obs.saved || obs.msr_after != obs.saved;
    flag_errors = obs.armed != obs.returned || (obs.armed & 512);
    mismatch = obs.pid != obs.cpu; out = obs.pid >= num_online_cpus();
    failures += !!(timeout || errors || value_errors || flag_errors); mismatches += mismatch; outside += out; ++cases;
    pr_info("PX3_TSCAUX_CASE target_cpu=%u context=%u slot=%u trial=%u task_cpu=%u task_pc=%u cpu=%u pc=%u hard=%u irq_disabled=%u pf_disabled=%u window_irq=%u cpu_after=%u pc_after=%u hard_after=%u irq_after=%u pf_after=%u\n",
            target_cpu, context, slot, trial, cpu, pc, obs.cpu, obs.pc, obs.hard, obs.irq_disabled, obs.pf_disabled, obs.window_irq,
            obs.cpu_after, obs.pc_after, obs.hard_after, obs.irq_after, obs.pf_after);
    pr_info("PX3_TSCAUX_STATE target_cpu=%u context=%u slot=%u trial=%u label=%llu sentinel=%llu saved=%llu original_pid=%llu pid=%llu ax=%llu dx=%llu cx=%llu restored_pid=%llu msr_after=%llu\n",
            target_cpu, context, slot, trial, (u64)labels[slot], SENTINEL, obs.saved, obs.original_pid, obs.pid, obs.ax, obs.dx, obs.cx, obs.restored_pid, obs.msr_after);
    pr_info("PX3_TSCAUX_TAIL target_cpu=%u context=%u slot=%u trial=%u armed=%llu returned=%llu mismatch=%u outside=%u value_errors=%u flag_errors=%u elapsed_ns=%llu wait_ns=%llu context_errors=%u timeout=%u\n",
            target_cpu, context, slot, trial, obs.armed, obs.returned, mismatch, out, value_errors, flag_errors, obs.elapsed_ns, wait_ns, errors, timeout);
   }
 complete(&done);
 while (!kthread_should_stop()) schedule_timeout_interruptible(HZ);
 return 0;
}
static int __init start(void)
{
 struct task_struct *task;
 unsigned int rdpid = boot_cpu_has(X86_FEATURE_RDPID), rdtscp = boot_cpu_has(X86_FEATURE_RDTSCP);
 pr_info("PX3_TSCAUX_SETUP online_cpus=%u slots=4 trials=%u supported_rdpid=%u supported_rdtscp=%u setup_errors=%u\n",
         num_online_cpus(), TRIALS, rdpid, rdtscp, !rdpid || !rdtscp || num_online_cpus() != 4);
 if (!rdpid || !rdtscp || num_online_cpus() != 4) return -EOPNOTSUPP;
 hrtimer_setup(&timer, tick, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 for (target_cpu = 0; target_cpu < 4; ++target_cpu) {
  reinit_completion(&done);
  task = kthread_create(worker, NULL, "px3-tscaux");
  if (IS_ERR(task)) return PTR_ERR(task);
  kthread_bind(task, target_cpu); wake_up_process(task);
  wait_for_completion(&done); kthread_stop(task);
 }
 pr_info("PX3_TSCAUX_RESULT cases=%u interrupts=%u mismatches=%u outside=%u failures=%u\n", cases, interrupts, mismatches, outside, failures);
 return failures ? -EINVAL : 0;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: software TSC_AUX labels versus actual Linux CPU number");
