// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: two-register shifts and the defined masked-count domain. */
#include <linux/module.h>
#include <linux/kthread.h>
#include <linux/completion.h>
#include <linux/hrtimer.h>
#include <linux/ktime.h>
#include <linux/uaccess.h>
#include <asm/cpufeature.h>

#define TRIALS 2
#define ARITHMETIC 0x8d5UL
static struct task_struct *worker_task;
static DECLARE_COMPLETION(done);
static struct hrtimer timer;
static unsigned int delivered, kind, width, count, failures, interrupts;
static unsigned int defined_cases, undefined_cases, full_width_cases, zero_cases;
static unsigned int zero32, zero_upper_cleared, zero_full_retained, one_masked;
static u64 initial, source_input;
static unsigned long initial_arithmetic;
struct observation {
 u64 output, source_output, elapsed_ns;
 unsigned long armed_arithmetic, returned_arithmetic;
 unsigned int cpu, pc, hard, irq_disabled, pf_disabled;
 unsigned int cpu_after, pc_after, hard_after, irq_after, pf_after;
};
static struct observation obs;
static void operate(void)
{
 u64 result = initial, source = source_input, begin;
 unsigned long seed = ((initial_arithmetic & 0xff) << 8) | !!(initial_arithmetic & 0x800);
 unsigned long armed, returned;
 obs.cpu = raw_smp_processor_id(); obs.pc = preempt_count(); obs.hard = in_hardirq();
 obs.irq_disabled = irqs_disabled(); obs.pf_disabled = pagefault_disabled();
 begin = ktime_get_ns();
 /* ADD seeds OF; SAHF seeds the other five arithmetic flags. The source
  * is tied for full-register observation but the instruction only reads it. */
#define DOUBLE(op, suffix, source_reg, output_reg) \
 asm volatile("addb $127, %%al\n\tsahf\n\tpushfq\n\tpopq %[armed]\n\t" \
              op suffix " %%cl, " source_reg ", " output_reg "\n\tpushfq\n\tpopq %[returned]" \
              : [output] "+&r"(result), [source] "+&r"(source), [armed] "=&r"(armed), \
                [returned] "=&r"(returned), "+a"(seed) \
              : "c"((unsigned long)count) : "memory", "cc")
 switch (width) {
 case 16:
  if (kind) DOUBLE("shrd", "w", "%w[source]", "%w[output]");
  else DOUBLE("shld", "w", "%w[source]", "%w[output]");
  break;
 case 32:
  if (kind) DOUBLE("shrd", "l", "%k[source]", "%k[output]");
  else DOUBLE("shld", "l", "%k[source]", "%k[output]");
  break;
 default:
  if (kind) DOUBLE("shrd", "q", "%[source]", "%[output]");
  else DOUBLE("shld", "q", "%[source]", "%[output]");
  break;
 }
#undef DOUBLE
 obs.elapsed_ns = ktime_get_ns() - begin; obs.output = result; obs.source_output = source;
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
 pr_info("PX3_DOUBLE_SETUP online_cpus=%u forms=2 widths=3 counts=10 modes=3 trials=%u sahf_supported=%u\n",
         num_online_cpus(), TRIALS, boot_cpu_has(X86_FEATURE_LAHF_LM));
 for (context = 0; context < 2; ++context)
  for (kind = 0; kind < 2; ++kind)
   for (width_slot = 0; width_slot < 3; ++width_slot)
    for (count_slot = 0; count_slot < 10; ++count_slot)
     for (mode = 0; mode < 3; ++mode)
      for (trial = 0; trial < TRIALS; ++trial) {
       unsigned int original_pc = preempt_count(), original_irq = irqs_disabled(), original_pf = pagefault_disabled();
       unsigned int cpu, pc, timeout = 0, errors, masked, value_defined, carry = 0, overflow = 0, parity = 0, bit;
       unsigned int value_errors, flag_errors, source_errors, upper_cleared, full_retained;
       unsigned long flag_mask = 0, expected_arithmetic = 0;
       u64 begin, wait_ns = 0, mask, low, source_low, expected_low = 0, expected_output = 0;
       width = 16U << width_slot;
       switch (count_slot) {
       case 0: count = 0; break; case 1: count = 1; break;
       case 2: count = width - 1; break; case 3: count = width; break;
       case 4: count = width + 1; break; case 5: count = 31; break;
       case 6: count = 32; break; case 7: count = 63; break;
       case 8: count = 64; break; default: count = 255; break;
       }
       masked = count & (width == 64 ? 63 : 31); value_defined = masked <= width;
       mask = width == 64 ? ~0ULL : (1ULL << width) - 1;
       low = mode == 0 ? 0 : mode == 1 ? mask : (1ULL << (width - 1)) | 3;
       source_low = mode == 0 ? mask : mode == 1 ? 0 : 0x5a5a5a5a5a5a5a5aULL & mask;
       initial = low | (0xdecafbad12340000ULL & ~mask);
       source_input = source_low | (0x123456789abc0000ULL & ~mask);
       initial_arithmetic = trial & 1 ? 0x40 : 0x895;
       if (value_defined) {
        expected_low = low; carry = initial_arithmetic & 1;
        if (!masked) { flag_mask = ARITHMETIC; expected_arithmetic = initial_arithmetic; }
        else {
         carry = kind ? !!(low & (1ULL << (masked - 1))) : !!(low & (1ULL << (width - masked)));
         if (masked == width) expected_low = source_low;
         else if (kind) expected_low = ((low >> masked) | (source_low << (width - masked))) & mask;
         else expected_low = ((low << masked) | (source_low >> (width - masked))) & mask;
         for (bit = 0; bit < 8; ++bit) parity ^= !!(expected_low & (1ULL << bit));
         if (masked == 1) overflow = !!(low & (1ULL << (width - 1))) ^ !!(expected_low & (1ULL << (width - 1)));
         flag_mask = 0xc5 | (masked == 1 ? 0x800 : 0);
         expected_arithmetic = carry | (!parity << 2) | (!expected_low << 6) |
                               (!!(expected_low & (1ULL << (width - 1))) << 7) | (overflow << 11);
        }
        expected_output = width == 32 ? expected_low : (initial & ~mask) | expected_low;
       }
       /* Undefined destination/flags get explicit unused zero placeholders,
        * never a result assertion or a range inferred from these samples. */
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
       value_errors = !value_defined ? 0 : width == 32 && !masked ?
                      (obs.output != initial && obs.output != expected_output) : obs.output != expected_output;
       flag_errors = obs.armed_arithmetic != initial_arithmetic ||
                     ((obs.returned_arithmetic ^ expected_arithmetic) & flag_mask);
       source_errors = obs.source_output != source_input;
       upper_cleared = width == 32 && !(obs.output >> 32); full_retained = obs.output == initial;
       failures += !!(timeout || errors || value_errors || flag_errors || source_errors);
       defined_cases += value_defined; undefined_cases += !value_defined;
       full_width_cases += value_defined && masked == width;
       if (!masked) {
        ++zero_cases; zero32 += width == 32; zero_upper_cleared += upper_cleared; zero_full_retained += full_retained;
       }
       one_masked += masked == 1; ++cases;
       pr_info("PX3_DOUBLE_CASE context=%u kind=%u width=%u count_slot=%u count=%u masked=%u value_defined=%u mode=%u trial=%u task_cpu=%u task_pc=%u cpu=%u pc=%u hard=%u irq_disabled=%u pf_disabled=%u cpu_after=%u pc_after=%u hard_after=%u irq_after=%u pf_after=%u initial=%llu source_input=%llu source_output=%llu initial_arithmetic=%lu armed_arithmetic=%lu output=%llu returned_arithmetic=%lu expected_low=%llu expected_output=%llu expected_carry=%u flag_mask=%lu expected_arithmetic=%lu value_errors=%u flag_errors=%u source_errors=%u upper_cleared=%u full_retained=%u elapsed_ns=%llu wait_ns=%llu context_errors=%u timeout=%u\n",
               context, kind, width, count_slot, count, masked, value_defined, mode, trial, cpu, pc, obs.cpu, obs.pc, obs.hard,
               obs.irq_disabled, obs.pf_disabled, obs.cpu_after, obs.pc_after, obs.hard_after, obs.irq_after,
               obs.pf_after, initial, source_input, obs.source_output, initial_arithmetic, obs.armed_arithmetic,
               obs.output, obs.returned_arithmetic, expected_low, expected_output, carry, flag_mask,
               expected_arithmetic, value_errors, flag_errors, source_errors, upper_cleared, full_retained,
               obs.elapsed_ns, wait_ns, errors, timeout);
       if (failures) goto finish;
      }
finish:
 pr_info("PX3_DOUBLE_RESULT cases=%u interrupts=%u defined_cases=%u undefined_cases=%u full_width_cases=%u zero_cases=%u zero32=%u zero_upper_cleared=%u zero_full_retained=%u one_masked=%u failures=%u\n",
         cases, interrupts, defined_cases, undefined_cases, full_width_cases, zero_cases, zero32,
         zero_upper_cleared, zero_full_retained, one_masked, failures);
 complete(&done);
 while (!kthread_should_stop()) schedule_timeout_interruptible(HZ);
 return 0;
}
static int __init start(void)
{
 if (!boot_cpu_has(X86_FEATURE_LAHF_LM)) return -EOPNOTSUPP;
 hrtimer_setup(&timer, tick, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 worker_task = kthread_create(worker, NULL, "px3-double-shift");
 if (IS_ERR(worker_task)) return PTR_ERR(worker_task);
 kthread_bind(worker_task, 1);
 wake_up_process(worker_task); wait_for_completion(&done); kthread_stop(worker_task);
 return failures ? -EINVAL : 0;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: double-shift defined count domain and source register");
