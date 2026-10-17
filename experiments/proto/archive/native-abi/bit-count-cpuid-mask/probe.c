// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: masked CPUID need not change bit-count instruction behavior. */
#include <linux/module.h>
#include <linux/kthread.h>
#include <linux/completion.h>
#include <linux/hrtimer.h>
#include <linux/ktime.h>
#include <linux/uaccess.h>
#include <asm/processor.h>
#include <asm/cpufeature.h>

#define TRIALS 8
static struct task_struct *worker_task;
static DECLARE_COMPLETION(done);
static struct hrtimer timer;
static unsigned int delivered, kind, width, failures, interrupts;
static unsigned int prefixed, count_matches, scan_matches, count_only, scan_only, both_matches, unknown, legacy_zeros;
static u64 input, initial;
struct observation {
 u64 output, elapsed_ns;
 unsigned int carry, zero;
 unsigned int cpu, pc, hard, irq_disabled, pf_disabled;
 unsigned int cpu_after, pc_after, hard_after, irq_after, pf_after;
};
static struct observation obs;
static void operate(void)
{
 u64 result = initial, begin;
 u8 carry, zero;
 obs.cpu = raw_smp_processor_id(); obs.pc = preempt_count(); obs.hard = in_hardirq();
 obs.irq_disabled = irqs_disabled(); obs.pf_disabled = pagefault_disabled();
 begin = ktime_get_ns();
 /* Fixed encodings execute without an alternatives/CPUID dispatch. CF starts
  * set, but legacy BSF/BSR do not promise its value. SETcc preserves flags. */
#define COUNT(op, suffix, input_reg, output_reg) \
 asm volatile("stc\n\t" op suffix " " input_reg ", " output_reg "\n\tsetc %[carry]\n\tsetz %[zero]" \
              : [output] "+&r"(result), [carry] "=&q"(carry), [zero] "=&q"(zero) \
              : [input] "r"(input) : "memory", "cc")
 if (width == 32) {
  switch (kind) {
  case 0: COUNT("bsf", "l", "%k[input]", "%k[output]"); break;
  case 1: COUNT("bsr", "l", "%k[input]", "%k[output]"); break;
  case 2: COUNT("tzcnt", "l", "%k[input]", "%k[output]"); break;
  default: COUNT("lzcnt", "l", "%k[input]", "%k[output]"); break;
  }
 } else {
  switch (kind) {
  case 0: COUNT("bsf", "q", "%[input]", "%[output]"); break;
  case 1: COUNT("bsr", "q", "%[input]", "%[output]"); break;
  case 2: COUNT("tzcnt", "q", "%[input]", "%[output]"); break;
  default: COUNT("lzcnt", "q", "%[input]", "%[output]"); break;
  }
 }
#undef COUNT
 obs.elapsed_ns = ktime_get_ns() - begin; obs.output = result; obs.carry = carry; obs.zero = zero;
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
 unsigned int context, width_slot, mode, trial, cases = 0, a, b, c, d, bmi1, abm;
 cpuid_count(7, 0, &a, &b, &c, &d); bmi1 = !!(b & (1U << 3));
 cpuid(0x80000001, &a, &b, &c, &d); abm = !!(c & (1U << 5));
 pr_info("PX3_COUNT_SETUP online_cpus=%u cpuid_bmi1=%u cpuid_abm=%u kernel_bmi1=%u kernel_abm=%u forms=4 widths=2 modes=6 trials=%u\n",
         num_online_cpus(), bmi1, abm, boot_cpu_has(X86_FEATURE_BMI1), boot_cpu_has(X86_FEATURE_ABM), TRIALS);
 for (context = 0; context < 2; ++context)
  for (kind = 0; kind < 4; ++kind)
   for (width_slot = 0; width_slot < 2; ++width_slot)
    for (mode = 0; mode < 6; ++mode)
     for (trial = 0; trial < TRIALS; ++trial) {
      unsigned int original_pc = preempt_count(), original_irq = irqs_disabled(), original_pf = pagefault_disabled();
      unsigned int cpu, pc, timeout = 0, errors, bit, trailing, leading, scan, count, count_match, scan_match;
      u64 begin, wait_ns = 0;
      width = width_slot ? 64 : 32; input = 0;
      switch (mode) {
      case 1: input = 1; break;
      case 2: input = 1ULL << (width - 1); break;
      case 3: input = 0x10; break;
      case 4: input = width == 32 ? 0xffffffffULL : ~0ULL; break;
      case 5: input = (1ULL << (width - 1)) | 0x10; break;
      }
      initial = 0xdecafbad12340000ULL | trial;
      trailing = width; leading = width;
      for (bit = 0; bit < width; ++bit) if (input & (1ULL << bit)) { trailing = bit; break; }
      for (bit = width; bit > 0; --bit) if (input & (1ULL << (bit - 1))) { leading = width - bit; break; }
      count = kind & 1 ? leading : trailing;
      scan = kind & 1 ? width - 1 - leading : trailing;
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
      count_match = obs.output == count && obs.carry == !input && obs.zero == !count;
      /* Zero legacy destination and legacy CF are undefined: record them,
       * compare only the defined ZF and nonzero result. No range is inferred. */
      scan_match = obs.zero == !input && (!input || obs.output == scan);
      failures += !!(timeout || errors || (kind < 2 ? !scan_match : (!count_match && !scan_match)));
      if (kind >= 2) {
       ++prefixed; count_matches += count_match; scan_matches += scan_match;
       count_only += count_match && !scan_match; scan_only += scan_match && !count_match;
       both_matches += count_match && scan_match; unknown += !count_match && !scan_match;
      } else legacy_zeros += !input;
      ++cases;
      pr_info("PX3_COUNT_CASE context=%u kind=%u width=%u mode=%u trial=%u task_cpu=%u task_pc=%u cpu=%u pc=%u hard=%u irq_disabled=%u pf_disabled=%u cpu_after=%u pc_after=%u hard_after=%u irq_after=%u pf_after=%u input=%llu initial=%llu output=%llu carry=%u zero=%u expected_count=%u expected_scan=%u count_match=%u scan_match=%u elapsed_ns=%llu wait_ns=%llu context_errors=%u timeout=%u\n",
              context, kind, width, mode, trial, cpu, pc, obs.cpu, obs.pc, obs.hard, obs.irq_disabled, obs.pf_disabled,
              obs.cpu_after, obs.pc_after, obs.hard_after, obs.irq_after, obs.pf_after, input, initial, obs.output,
              obs.carry, obs.zero, count, scan, count_match, scan_match, obs.elapsed_ns, wait_ns, errors, timeout);
      if (failures) goto finish;
     }
finish:
 pr_info("PX3_COUNT_RESULT cases=%u interrupts=%u prefixed=%u count_matches=%u scan_matches=%u count_only=%u scan_only=%u both_matches=%u unknown=%u legacy_zeros=%u failures=%u\n",
         cases, interrupts, prefixed, count_matches, scan_matches, count_only, scan_only, both_matches, unknown, legacy_zeros, failures);
 complete(&done);
 while (!kthread_should_stop()) schedule_timeout_interruptible(HZ);
 return 0;
}
static int __init start(void)
{
 hrtimer_setup(&timer, tick, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 worker_task = kthread_create(worker, NULL, "px3-count-mask");
 if (IS_ERR(worker_task)) return PTR_ERR(worker_task);
 kthread_bind(worker_task, 1);
 wake_up_process(worker_task); wait_for_completion(&done); kthread_stop(worker_task);
 return failures ? -EINVAL : 0;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: bit-count register/flag behavior under CPUID masking");
