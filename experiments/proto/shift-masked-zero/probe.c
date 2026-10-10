// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: masked shift counts, full registers and defined flags. */
#include <linux/module.h>
#include <linux/kthread.h>
#include <linux/completion.h>
#include <linux/hrtimer.h>
#include <linux/ktime.h>
#include <linux/uaccess.h>
#include <asm/cpufeature.h>

#define TRIALS 4
#define ARITHMETIC 0x8d5UL
static const unsigned int counts[] = {0, 1, 31, 32, 33, 63, 64, 65, 255};
static struct task_struct *worker_task;
static DECLARE_COMPLETION(done);
static struct hrtimer timer;
static unsigned int delivered, kind, width, count, failures, interrupts;
static unsigned int zero_effective, zero32, zero64, zero_upper_cleared, zero_full_retained, one_effective;
static u64 initial;
static unsigned long initial_arithmetic;
struct observation {
 u64 output, elapsed_ns;
 unsigned long armed_arithmetic, returned_arithmetic;
 unsigned int cpu, pc, hard, irq_disabled, pf_disabled;
 unsigned int cpu_after, pc_after, hard_after, irq_after, pf_after;
};
static struct observation obs;
static void operate(void)
{
 u64 result = initial, begin;
 unsigned long seed = ((initial_arithmetic & 0xff) << 8) | !!(initial_arithmetic & 0x800);
 unsigned long armed, returned;
 obs.cpu = raw_smp_processor_id(); obs.pc = preempt_count(); obs.hard = in_hardirq();
 obs.irq_disabled = irqs_disabled(); obs.pf_disabled = pagefault_disabled();
 begin = ktime_get_ns();
 /* AL=1/0 plus 127 sets/clears OF; SAHF then supplies the other five
  * arithmetic flags from AH without changing IF. PUSH/POP preserve flags. */
#define SHIFT(op, suffix, output_reg) \
 asm volatile("addb $127, %%al\n\tsahf\n\tpushfq\n\tpopq %[armed]\n\t" \
              op suffix " %%cl, " output_reg "\n\tpushfq\n\tpopq %[returned]" \
              : [output] "+&r"(result), [armed] "=&r"(armed), [returned] "=&r"(returned), "+a"(seed) \
              : "c"((unsigned long)count) : "memory", "cc")
 if (width == 32) {
  switch (kind) {
  case 0: SHIFT("shl", "l", "%k[output]"); break;
  case 1: SHIFT("shr", "l", "%k[output]"); break;
  default: SHIFT("sar", "l", "%k[output]"); break;
  }
 } else {
  switch (kind) {
  case 0: SHIFT("shl", "q", "%[output]"); break;
  case 1: SHIFT("shr", "q", "%[output]"); break;
  default: SHIFT("sar", "q", "%[output]"); break;
  }
 }
#undef SHIFT
 obs.elapsed_ns = ktime_get_ns() - begin; obs.output = result;
 obs.armed_arithmetic = armed & ARITHMETIC; obs.returned_arithmetic = returned & ARITHMETIC;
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
 unsigned int context, width_slot, count_slot, mode, trial, cases = 0;
 pr_info("PX3_SHIFT_SETUP online_cpus=%u forms=3 widths=2 counts=%zu modes=4 trials=%u sahf_supported=%u\n",
         num_online_cpus(), ARRAY_SIZE(counts), TRIALS, boot_cpu_has(X86_FEATURE_LAHF_LM));
 for (context = 0; context < 2; ++context)
  for (kind = 0; kind < 3; ++kind)
   for (width_slot = 0; width_slot < 2; ++width_slot)
    for (count_slot = 0; count_slot < ARRAY_SIZE(counts); ++count_slot)
     for (mode = 0; mode < 4; ++mode)
      for (trial = 0; trial < TRIALS; ++trial) {
       unsigned int original_pc = preempt_count(), original_irq = irqs_disabled(), original_pf = pagefault_disabled();
       unsigned int cpu, pc, timeout = 0, errors, effective, carry = 0, overflow = 0, parity = 0, bit;
       unsigned int value_errors, flag_errors, upper_cleared, full_retained;
       unsigned long flag_mask, expected_arithmetic;
       u64 begin, wait_ns = 0, mask, low, expected_low, expected_output;
       width = width_slot ? 64 : 32; count = counts[count_slot]; effective = count & (width - 1);
       mask = width == 32 ? 0xffffffffULL : ~0ULL;
       low = mode == 0 ? 0 : mode == 1 ? 1 : mode == 2 ? 1ULL << (width - 1) : mask;
       initial = low | (width == 32 ? 0xdecafbad00000000ULL : 0);
       initial_arithmetic = trial & 1 ? 0x40 : 0x895;
       expected_low = low;
       if (effective) {
        carry = kind == 0 ? !!(low & (1ULL << (width - effective))) : !!(low & (1ULL << (effective - 1)));
        if (!kind) expected_low = (low << effective) & mask;
        else {
         expected_low = low >> effective;
         if (kind == 2 && (low & (1ULL << (width - 1)))) expected_low |= mask ^ (mask >> effective);
        }
        for (bit = 0; bit < 8; ++bit) parity ^= !!(expected_low & (1ULL << bit));
        if (effective == 1) overflow = kind == 0 ? !!(expected_low & (1ULL << (width - 1))) ^ carry : kind == 1 ? !!(low & (1ULL << (width - 1))) : 0;
        flag_mask = 0xc5 | (effective == 1 ? 0x800 : 0);
        expected_arithmetic = carry | (!parity << 2) | (!expected_low << 6) |
                              (!!(expected_low & (1ULL << (width - 1))) << 7) | (overflow << 11);
       } else { flag_mask = ARITHMETIC; expected_arithmetic = initial_arithmetic; }
       expected_output = expected_low;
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
                 obs.hard_after != obs.hard || obs.irq_after != obs.irq_disabled || obs.pf_after != obs.pf_disabled;
       errors += context ? (!obs.hard || !obs.irq_disabled) : (obs.hard || obs.irq_disabled != original_irq || obs.pc != pc);
       /* At zero 32-bit count, classify the upper half rather than assume
        * that skipping the instruction and writing a 32-bit result agree. */
       value_errors = width == 32 && !effective ? (obs.output != initial && obs.output != expected_output) : obs.output != expected_output;
       flag_errors = obs.armed_arithmetic != initial_arithmetic ||
                     ((obs.returned_arithmetic ^ expected_arithmetic) & flag_mask);
       upper_cleared = width == 32 && !(obs.output >> 32); full_retained = obs.output == initial;
       failures += !!(timeout || errors || value_errors || flag_errors);
       if (!effective) {
        ++zero_effective; zero32 += width == 32; zero64 += width == 64;
        zero_upper_cleared += upper_cleared; zero_full_retained += full_retained;
       }
       one_effective += effective == 1; ++cases;
       pr_info("PX3_SHIFT_CASE context=%u kind=%u width=%u count_slot=%u count=%u effective=%u mode=%u trial=%u task_cpu=%u task_pc=%u cpu=%u pc=%u hard=%u irq_disabled=%u pf_disabled=%u cpu_after=%u pc_after=%u hard_after=%u irq_after=%u pf_after=%u initial=%llu initial_arithmetic=%lu armed_arithmetic=%lu output=%llu returned_arithmetic=%lu expected_low=%llu expected_output=%llu flag_mask=%lu expected_arithmetic=%lu value_errors=%u flag_errors=%u upper_cleared=%u full_retained=%u elapsed_ns=%llu wait_ns=%llu context_errors=%u timeout=%u\n",
               context, kind, width, count_slot, count, effective, mode, trial, cpu, pc, obs.cpu, obs.pc, obs.hard,
               obs.irq_disabled, obs.pf_disabled, obs.cpu_after, obs.pc_after, obs.hard_after, obs.irq_after,
               obs.pf_after, initial, initial_arithmetic, obs.armed_arithmetic, obs.output, obs.returned_arithmetic,
               expected_low, expected_output, flag_mask, expected_arithmetic, value_errors, flag_errors,
               upper_cleared, full_retained, obs.elapsed_ns, wait_ns, errors, timeout);
       if (failures) goto finish;
      }
finish:
 pr_info("PX3_SHIFT_RESULT cases=%u interrupts=%u zero_effective=%u zero32=%u zero64=%u zero_upper_cleared=%u zero_full_retained=%u one_effective=%u failures=%u\n",
         cases, interrupts, zero_effective, zero32, zero64, zero_upper_cleared, zero_full_retained, one_effective, failures);
 complete(&done);
 while (!kthread_should_stop()) schedule_timeout_interruptible(HZ);
 return 0;
}
static int __init start(void)
{
 if (!boot_cpu_has(X86_FEATURE_LAHF_LM)) return -EOPNOTSUPP;
 hrtimer_setup(&timer, tick, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 worker_task = kthread_create(worker, NULL, "px3-shift-zero");
 if (IS_ERR(worker_task)) return PTR_ERR(worker_task);
 kthread_bind(worker_task, 1);
 wake_up_process(worker_task); wait_for_completion(&done); kthread_stop(worker_task);
 return failures ? -EINVAL : 0;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: shift count masking, zero-count full register and flags");
