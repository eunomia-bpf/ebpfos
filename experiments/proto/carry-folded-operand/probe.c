// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: ADC/SBB flags versus a folded ADD/SUB operand. */
#include <linux/module.h>
#include <linux/kthread.h>
#include <linux/completion.h>
#include <linux/hrtimer.h>
#include <linux/ktime.h>
#include <linux/uaccess.h>
#include <asm/cpufeature.h>

#define ARITHMETIC 0x8d5UL
static struct task_struct *worker_task;
static DECLARE_COMPLETION(done);
static struct hrtimer timer;
static unsigned int delivered, kind, width, failures, interrupts;
static unsigned int values_equal, flags_different, cf_different, af_different, of_different, folded_wraps;
static u64 initial, source_input, folded_input;
static unsigned long initial_arithmetic;
struct observation {
 u64 output, folded_output, source_output, folded_source_output, elapsed_ns, folded_elapsed_ns;
 unsigned long armed_arithmetic, returned_arithmetic, folded_armed, folded_arithmetic;
 unsigned int cpu, pc, hard, irq_disabled, pf_disabled;
 unsigned int cpu_after, pc_after, hard_after, irq_after, pf_after;
};
static struct observation obs;

static void operate(void)
{
 unsigned int folded;
 obs.cpu = raw_smp_processor_id(); obs.pc = preempt_count(); obs.hard = in_hardirq();
 obs.irq_disabled = irqs_disabled(); obs.pf_disabled = pagefault_disabled();
 for (folded = 0; folded < 2; ++folded) {
  u64 result = initial, source = folded ? folded_input : source_input, begin;
  unsigned long seed = ((initial_arithmetic & 0xff) << 8) | !!(initial_arithmetic & 0x800);
  unsigned long armed, returned;
  begin = ktime_get_ns();
  /* Seed OF with ADD, then CF/PF/AF/ZF/SF with SAHF. A fresh seed and
   * original destination are used for each of the two native controls. */
#define ARITH(op, suffix, source_reg, output_reg) \
  asm volatile("addb $127, %%al\n\tsahf\n\tpushfq\n\tpopq %[armed]\n\t" \
               op suffix " " source_reg ", " output_reg "\n\tpushfq\n\tpopq %[returned]" \
               : [output] "+&r"(result), [source] "+&r"(source), [armed] "=&r"(armed), \
                 [returned] "=&r"(returned), "+a"(seed) : : "memory", "cc")
#define SELECT(suffix, sr, dr) \
  do { \
   if (folded) { \
    if (kind) ARITH("sub", suffix, sr, dr); \
    else ARITH("add", suffix, sr, dr); \
   } else { \
    if (kind) ARITH("sbb", suffix, sr, dr); \
    else ARITH("adc", suffix, sr, dr); \
   } \
  } while (0)
  switch (width) {
  case 8: SELECT("b", "%b[source]", "%b[output]"); break;
  case 16: SELECT("w", "%w[source]", "%w[output]"); break;
  case 32: SELECT("l", "%k[source]", "%k[output]"); break;
  default: SELECT("q", "%[source]", "%[output]"); break;
  }
#undef SELECT
#undef ARITH
  if (folded) {
   obs.folded_elapsed_ns = ktime_get_ns() - begin;
   obs.folded_output = result; obs.folded_source_output = source;
   obs.folded_armed = armed & ARITHMETIC; obs.folded_arithmetic = returned & ARITHMETIC;
  } else {
   obs.elapsed_ns = ktime_get_ns() - begin;
   obs.output = result; obs.source_output = source;
   obs.armed_arithmetic = armed & ARITHMETIC; obs.returned_arithmetic = returned & ARITHMETIC;
  }
 }
 obs.cpu_after = raw_smp_processor_id(); obs.pc_after = preempt_count();
 obs.hard_after = in_hardirq(); obs.irq_after = irqs_disabled(); obs.pf_after = pagefault_disabled();
}

static unsigned long expected_flags(u64 a, u64 b, unsigned int carry, u64 mask, u64 sign)
{
 u64 intermediate = (kind ? a - b : a + b) & mask;
 u64 result = (kind ? intermediate - carry : intermediate + carry) & mask;
 unsigned int cf, af, of, parity = 0, bit;
 cf = kind ? (a < b || intermediate < carry) : (intermediate < a || result < intermediate);
 af = kind ? ((a & 15) < (b & 15) + carry) : ((a & 15) + (b & 15) + carry > 15);
 of = !!((kind ? ((a ^ b) & (a ^ result)) : (~(a ^ b) & (a ^ result))) & sign);
 for (bit = 0; bit < 8; ++bit) parity ^= !!(result & (1ULL << bit));
 return cf | (!parity << 2) | (af << 4) | (!result << 6) | (!!(result & sign) << 7) | (of << 11);
}

static enum hrtimer_restart tick(struct hrtimer *unused)
{
 operate(); ++interrupts; smp_store_release(&delivered, 1);
 return HRTIMER_NORESTART;
}

static int worker(void *unused)
{
 unsigned int context, width_slot, mode, trial, cases = 0;
 pr_info("PX3_CARRY_SETUP online_cpus=%u forms=4 widths=4 modes=10 trials=2 sahf_supported=%u\n",
         num_online_cpus(), boot_cpu_has(X86_FEATURE_LAHF_LM));
 for (context = 0; context < 2; ++context)
  for (kind = 0; kind < 2; ++kind)
   for (width_slot = 0; width_slot < 4; ++width_slot)
    for (mode = 0; mode < 10; ++mode)
     for (trial = 0; trial < 2; ++trial) {
      unsigned int original_pc = preempt_count(), original_irq = irqs_disabled(), original_pf = pagefault_disabled();
      unsigned int cpu, pc, timeout = 0, errors, carry, difference, value_errors, flag_errors, source_errors;
      unsigned long expected_arithmetic, folded_expected_arithmetic;
      u64 begin, wait_ns = 0, mask, sign, low, source_low, folded_low, expected_low, expected_output;
      width = 8U << width_slot; sign = 1ULL << (width - 1);
      mask = width == 64 ? ~0ULL : (1ULL << width) - 1;
      switch (mode) {
      case 0: low = 0; source_low = mask; break;
      case 1: low = mask; source_low = mask; break;
      case 2: low = sign; source_low = mask; break;
      case 3: low = 0; source_low = sign - 1; break;
      case 4: low = sign - 1; source_low = sign - 1; break;
      case 5: low = sign; source_low = sign - 1; break;
      case 6: low = 0; source_low = 15; break;
      case 7: low = 15; source_low = 15; break;
      case 8: low = mask; source_low = 0; break;
      default: low = sign; source_low = 0; break;
      }
      initial_arithmetic = trial ? 0x40 : 0x895; carry = initial_arithmetic & 1;
      folded_low = (source_low + carry) & mask;
      initial = low | (0xdecafbad12340000ULL & ~mask);
      source_input = source_low | (0x123456789abc0000ULL & ~mask);
      folded_input = folded_low | (source_input & ~mask);
      expected_low = (kind ? low - source_low - carry : low + source_low + carry) & mask;
      expected_output = width == 32 ? expected_low : (initial & ~mask) | expected_low;
      expected_arithmetic = expected_flags(low, source_low, carry, mask, sign);
      folded_expected_arithmetic = expected_flags(low, folded_low, 0, mask, sign);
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
      value_errors = obs.output != expected_output || obs.folded_output != expected_output;
      flag_errors = obs.armed_arithmetic != initial_arithmetic || obs.folded_armed != initial_arithmetic ||
                    obs.returned_arithmetic != expected_arithmetic || obs.folded_arithmetic != folded_expected_arithmetic;
      source_errors = obs.source_output != source_input || obs.folded_source_output != folded_input;
      difference = obs.returned_arithmetic ^ obs.folded_arithmetic;
      failures += !!(timeout || errors || value_errors || flag_errors || source_errors);
      values_equal += obs.output == obs.folded_output; flags_different += !!difference;
      cf_different += !!(difference & 1); af_different += !!(difference & 16); of_different += !!(difference & 0x800);
      folded_wraps += folded_low < source_low; ++cases;
      pr_info("PX3_CARRY_CASE context=%u kind=%u width=%u mode=%u trial=%u task_cpu=%u task_pc=%u cpu=%u pc=%u hard=%u irq_disabled=%u pf_disabled=%u cpu_after=%u pc_after=%u hard_after=%u irq_after=%u pf_after=%u initial=%llu source_input=%llu folded_input=%llu source_output=%llu folded_source_output=%llu initial_arithmetic=%lu armed_arithmetic=%lu folded_armed=%lu output=%llu folded_output=%llu returned_arithmetic=%lu folded_arithmetic=%lu expected_low=%llu expected_output=%llu expected_arithmetic=%lu folded_expected_arithmetic=%lu carry_in=%u flag_difference=%u value_errors=%u flag_errors=%u source_errors=%u elapsed_ns=%llu folded_elapsed_ns=%llu wait_ns=%llu context_errors=%u timeout=%u\n",
              context, kind, width, mode, trial, cpu, pc, obs.cpu, obs.pc, obs.hard,
              obs.irq_disabled, obs.pf_disabled, obs.cpu_after, obs.pc_after, obs.hard_after, obs.irq_after,
              obs.pf_after, initial, source_input, folded_input, obs.source_output, obs.folded_source_output,
              initial_arithmetic, obs.armed_arithmetic, obs.folded_armed, obs.output, obs.folded_output,
              obs.returned_arithmetic, obs.folded_arithmetic, expected_low, expected_output, expected_arithmetic,
              folded_expected_arithmetic, carry, difference, value_errors, flag_errors, source_errors,
              obs.elapsed_ns, obs.folded_elapsed_ns, wait_ns, errors, timeout);
      if (failures) goto finish;
     }
finish:
 pr_info("PX3_CARRY_RESULT cases=%u interrupts=%u values_equal=%u flags_different=%u cf_different=%u af_different=%u of_different=%u folded_wraps=%u failures=%u\n",
         cases, interrupts, values_equal, flags_different, cf_different, af_different, of_different, folded_wraps, failures);
 complete(&done);
 while (!kthread_should_stop()) schedule_timeout_interruptible(HZ);
 return 0;
}

static int __init start(void)
{
 if (!boot_cpu_has(X86_FEATURE_LAHF_LM)) return -EOPNOTSUPP;
 hrtimer_setup(&timer, tick, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 worker_task = kthread_create(worker, NULL, "px3-carry-fold");
 if (IS_ERR(worker_task)) return PTR_ERR(worker_task);
 kthread_bind(worker_task, 1);
 wake_up_process(worker_task); wait_for_completion(&done); kthread_stop(worker_task);
 return failures ? -EINVAL : 0;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: carry/borrow flags versus folded arithmetic operands");
