// SPDX-License-Identifier: GPL-2.0
/* Native control: register compare/exchange, aliases and complete writes. */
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
static unsigned int delivered, width, form, failures, interrupts;
static unsigned int successes, mismatches, failed32_destination_clears, failed32_accumulator_clears;
static u64 input_a, input_d, input_s;
static unsigned long initial_arithmetic;
struct observation {
 u64 a, d, s, elapsed;
 unsigned long armed, returned;
 unsigned int cpu, pc, hard, irq_disabled, pf_disabled;
 unsigned int cpu_after, pc_after, hard_after, irq_after, pf_after;
};
static struct observation obs;

static void operate(void)
{
 u64 d = input_d, s = input_s, begin;
 unsigned long seed = ((initial_arithmetic & 0xff) << 8) | !!(initial_arithmetic & 0x800);
 unsigned long armed, returned;
 obs.cpu = raw_smp_processor_id(); obs.pc = preempt_count(); obs.hard = in_hardirq();
 obs.irq_disabled = irqs_disabled(); obs.pf_disabled = pagefault_disabled();
 begin = ktime_get_ns();
 /* SAHF uses AX, so restore the complete accumulator with flag-neutral MOV
  * before recording the seed and executing CMPXCHG. All inputs are distinct
  * constraints; aliases are explicit in the instruction text. */
#define EXECUTE(instruction) \
 asm volatile("addb $127, %%al\n\tsahf\n\tmovq %[original_a], %%rax\n\tpushfq\n\tpopq %[armed]\n\t" \
              instruction "\n\tpushfq\n\tpopq %[returned]" \
              : [dest] "+&r"(d), [source] "+&r"(s), "+a"(seed), \
                [armed] "=&r"(armed), [returned] "=&r"(returned) \
              : [original_a] "r"(input_a) : "memory", "cc")
#define SELECT(suffix, dr, sr, ar) \
 do { \
  switch (form) { \
  case 0: EXECUTE("cmpxchg" suffix " " sr ", " dr); break; \
  case 1: EXECUTE("cmpxchg" suffix " " ar ", " dr); break; \
  case 2: EXECUTE("cmpxchg" suffix " " sr ", " ar); break; \
  default: EXECUTE("cmpxchg" suffix " " dr ", " dr); break; \
  } \
 } while (0)
 switch (width) {
 case 8: SELECT("b", "%b[dest]", "%b[source]", "%%al"); break;
 case 16: SELECT("w", "%w[dest]", "%w[source]", "%%ax"); break;
 case 32: SELECT("l", "%k[dest]", "%k[source]", "%%eax"); break;
 default: SELECT("q", "%[dest]", "%[source]", "%%rax"); break;
 }
#undef SELECT
#undef EXECUTE
 obs.a = seed; obs.d = d; obs.s = s;
 obs.armed = armed & ARITHMETIC; obs.returned = returned & ARITHMETIC;
 obs.elapsed = ktime_get_ns() - begin;
 obs.cpu_after = raw_smp_processor_id(); obs.pc_after = preempt_count();
 obs.hard_after = in_hardirq(); obs.irq_after = irqs_disabled(); obs.pf_after = pagefault_disabled();
}

static unsigned long subtraction_flags(u64 a, u64 b, u64 mask, u64 sign)
{
 u64 result = (a - b) & mask;
 unsigned int bit, parity = 0;
 for (bit = 0; bit < 8; ++bit) parity ^= !!(result & (1ULL << bit));
 return (a < b) | (!parity << 2) | (!!((a ^ b ^ result) & 16) << 4) |
        (!result << 6) | (!!(result & sign) << 7) | (!!((a ^ b) & (a ^ result) & sign) << 11);
}

static u64 write_operand(u64 original, u64 value, u64 mask)
{
 return width == 32 ? value & mask : (original & ~mask) | (value & mask);
}

static enum hrtimer_restart tick(struct hrtimer *unused)
{
 operate(); ++interrupts; smp_store_release(&delivered, 1);
 return HRTIMER_NORESTART;
}

static int worker(void *unused)
{
 unsigned int context, width_slot, mode, trial, cases = 0;
 pr_info("PX3_CXREG_SETUP online_cpus=%u forms=4 widths=4 modes=8 trials=2 sahf_supported=%u\n",
         num_online_cpus(), boot_cpu_has(X86_FEATURE_LAHF_LM));
 for (context = 0; context < 2; ++context)
  for (width_slot = 0; width_slot < 4; ++width_slot)
   for (form = 0; form < 4; ++form)
    for (mode = 0; mode < 8; ++mode)
     for (trial = 0; trial < 2; ++trial) {
      unsigned int original_pc = preempt_count(), original_irq = irqs_disabled(), original_pf = pagefault_disabled();
      unsigned int cpu, pc, timeout = 0, errors, value_errors, flag_errors, equal;
      unsigned long expected_flags;
      u64 begin, wait_ns = 0, mask, sign, a, d, s, expected_a, expected_d;
      width = 8U << width_slot; sign = 1ULL << (width - 1);
      mask = width == 64 ? ~0ULL : (1ULL << width) - 1;
      switch (mode) {
      case 0: a = 0; d = 0; break;
      case 1: a = 0; d = 1; break;
      case 2: a = 1; d = 0; break;
      case 3: a = sign; d = sign - 1; break;
      case 4: a = sign - 1; d = sign; break;
      case 5: a = mask; d = mask; break;
      case 6: a = mask; d = 0; break;
      default: a = 16; d = 15; break;
      }
      s = 0x123456789abcdef0ULL & mask;
      input_a = a | (0xdecafbad12340000ULL & ~mask);
      input_d = d | (0x876543219abc0000ULL & ~mask);
      input_s = s | (0x1122334455660000ULL & ~mask);
      initial_arithmetic = trial ? 0x40 : 0x895;
      equal = form == 2 || a == d;
      expected_flags = subtraction_flags(a, form == 2 ? a : d, mask, sign);
      expected_a = input_a; expected_d = input_d;
      /* Retain the initial unconditional destination-write hypothesis.
       * Measured 32-bit mismatches reject it; README/audit preserve that
       * failure rather than relabel the original module verdict. */
      if (form == 2) expected_a = write_operand(input_a, s, mask);
      else {
       expected_d = write_operand(input_d, equal ? (form == 1 ? a : form == 3 ? d : s) : d, mask);
       if (!equal) expected_a = write_operand(input_a, d, mask);
      }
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
      value_errors = obs.a != expected_a || obs.d != expected_d || obs.s != input_s;
      flag_errors = obs.armed != initial_arithmetic || obs.returned != expected_flags;
      failures += !!(timeout || errors || value_errors || flag_errors);
      successes += equal; mismatches += !equal;
      failed32_destination_clears += width == 32 && !equal && !(obs.d >> 32);
      failed32_accumulator_clears += width == 32 && !equal && !(obs.a >> 32);
      ++cases;
      pr_info("PX3_CXREG_CASE context=%u width=%u form=%u mode=%u trial=%u task_cpu=%u task_pc=%u cpu=%u pc=%u hard=%u irq_disabled=%u pf_disabled=%u cpu_after=%u pc_after=%u hard_after=%u irq_after=%u pf_after=%u input_a=%llu input_d=%llu input_s=%llu initial_arithmetic=%lu comparison_equal=%u\n",
              context, width, form, mode, trial, cpu, pc, obs.cpu, obs.pc, obs.hard,
              obs.irq_disabled, obs.pf_disabled, obs.cpu_after, obs.pc_after, obs.hard_after, obs.irq_after,
              obs.pf_after, input_a, input_d, input_s, initial_arithmetic, equal);
      pr_info("PX3_CXREG_STATE context=%u width=%u form=%u mode=%u trial=%u a=%llu d=%llu s=%llu armed=%lu returned=%lu expected_a=%llu expected_d=%llu expected_flags=%lu\n",
              context, width, form, mode, trial, obs.a, obs.d, obs.s, obs.armed, obs.returned,
              expected_a, expected_d, expected_flags);
      pr_info("PX3_CXREG_TAIL context=%u width=%u form=%u mode=%u trial=%u value_errors=%u flag_errors=%u elapsed=%llu wait_ns=%llu context_errors=%u timeout=%u\n",
              context, width, form, mode, trial, value_errors, flag_errors, obs.elapsed, wait_ns, errors, timeout);
     }
 pr_info("PX3_CXREG_RESULT cases=%u interrupts=%u successes=%u mismatches=%u failed32_destination_clears=%u failed32_accumulator_clears=%u failures=%u\n",
         cases, interrupts, successes, mismatches, failed32_destination_clears, failed32_accumulator_clears, failures);
 complete(&done);
 while (!kthread_should_stop()) schedule_timeout_interruptible(HZ);
 return 0;
}

static int __init start(void)
{
 if (!boot_cpu_has(X86_FEATURE_LAHF_LM)) return -EOPNOTSUPP;
 hrtimer_setup(&timer, tick, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 worker_task = kthread_create(worker, NULL, "px3-cxreg");
 if (IS_ERR(worker_task)) return PTR_ERR(worker_task);
 kthread_bind(worker_task, 1);
 wake_up_process(worker_task); wait_for_completion(&done); kthread_stop(worker_task);
 return failures ? -EINVAL : 0;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: register CMPXCHG aliases and complete register writes");
