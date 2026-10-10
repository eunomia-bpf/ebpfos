// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: NEG versus NOT/ADD with an actual carry consumer. */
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
static unsigned int delivered, width, failures, interrupts;
static unsigned int values_equal, cf_differences, af_differences, receiver_differences;
static u64 initial, receiver_input = 0x1234567800000042ULL;
static unsigned long initial_arithmetic;
struct observation {
 u64 output, ordinary_output, receiver_output, ordinary_receiver_output, elapsed_ns, ordinary_elapsed_ns;
 unsigned long armed_arithmetic, returned_arithmetic, ordinary_armed, ordinary_arithmetic;
 unsigned int cpu, pc, hard, irq_disabled, pf_disabled;
 unsigned int cpu_after, pc_after, hard_after, irq_after, pf_after;
};
static struct observation obs;

static void operate(void)
{
 unsigned int ordinary;
 obs.cpu = raw_smp_processor_id(); obs.pc = preempt_count(); obs.hard = in_hardirq();
 obs.irq_disabled = irqs_disabled(); obs.pf_disabled = pagefault_disabled();
 for (ordinary = 0; ordinary < 2; ++ordinary) {
  u64 result = initial, receiver = receiver_input, begin;
  unsigned long seed = ((initial_arithmetic & 0xff) << 8) | !!(initial_arithmetic & 0x800);
  unsigned long armed, returned;
  begin = ktime_get_ns();
  /* The flags captured after the update flow directly into ADC, which
   * changes a distinct full-width receiver. PUSH/POP preserve the flags. */
#define UPDATE(instruction) \
  asm volatile("addb $127, %%al\n\tsahf\n\tpushfq\n\tpopq %[armed]\n\t" \
               instruction "\n\tpushfq\n\tpopq %[returned]\n\tadcq $0, %[receiver]" \
               : [output] "+&r"(result), [receiver] "+&r"(receiver), [armed] "=&r"(armed), \
                 [returned] "=&r"(returned), "+a"(seed) : : "memory", "cc")
#define SELECT(suffix, dr) \
  do { \
   if (ordinary) UPDATE("not" suffix " " dr "\n\tadd" suffix " $1, " dr); \
   else UPDATE("neg" suffix " " dr); \
  } while (0)
  switch (width) {
  case 8: SELECT("b", "%b[output]"); break;
  case 16: SELECT("w", "%w[output]"); break;
  case 32: SELECT("l", "%k[output]"); break;
  default: SELECT("q", "%[output]"); break;
  }
#undef SELECT
#undef UPDATE
  if (ordinary) {
   obs.ordinary_elapsed_ns = ktime_get_ns() - begin;
   obs.ordinary_output = result; obs.ordinary_receiver_output = receiver;
   obs.ordinary_armed = armed & ARITHMETIC; obs.ordinary_arithmetic = returned & ARITHMETIC;
  } else {
   obs.elapsed_ns = ktime_get_ns() - begin;
   obs.output = result; obs.receiver_output = receiver;
   obs.armed_arithmetic = armed & ARITHMETIC; obs.returned_arithmetic = returned & ARITHMETIC;
  }
 }
 obs.cpu_after = raw_smp_processor_id(); obs.pc_after = preempt_count();
 obs.hard_after = in_hardirq(); obs.irq_after = irqs_disabled(); obs.pf_after = pagefault_disabled();
}

static unsigned long flags_without_carry(u64 a, u64 result, u64 sign)
{
 unsigned int af, of, parity = 0, bit;
 af = !!(a & 15);
 of = a == sign;
 for (bit = 0; bit < 8; ++bit) parity ^= !!(result & (1ULL << bit));
 return (!parity << 2) | (af << 4) | (!result << 6) | (!!(result & sign) << 7) | (of << 11);
}

static enum hrtimer_restart tick(struct hrtimer *unused)
{
 operate(); ++interrupts; smp_store_release(&delivered, 1);
 return HRTIMER_NORESTART;
}

static int worker(void *unused)
{
 unsigned int context, width_slot, mode, trial, cases = 0;
 pr_info("PX3_NEG_SETUP online_cpus=%u forms=2 widths=4 modes=8 trials=2 sahf_supported=%u\n",
         num_online_cpus(), boot_cpu_has(X86_FEATURE_LAHF_LM));
 for (context = 0; context < 2; ++context)
   for (width_slot = 0; width_slot < 4; ++width_slot)
    for (mode = 0; mode < 8; ++mode)
     for (trial = 0; trial < 2; ++trial) {
      unsigned int original_pc = preempt_count(), original_irq = irqs_disabled(), original_pf = pagefault_disabled();
      unsigned int cpu, pc, timeout = 0, errors, carry, ordinary_carry, difference, value_errors, flag_errors, receiver_errors;
      unsigned long expected_arithmetic, ordinary_expected_arithmetic;
      u64 begin, wait_ns = 0, mask, sign, low, expected_low, expected_output, expected_receiver, ordinary_expected_receiver;
      width = 8U << width_slot; sign = 1ULL << (width - 1);
      mask = width == 64 ? ~0ULL : (1ULL << width) - 1;
      switch (mode) {
      case 0: low = 0; break; case 1: low = 1; break;
      case 2: low = 15; break; case 3: low = 16; break;
      case 4: low = sign - 1; break; case 5: low = sign; break;
      case 6: low = mask - 1; break; default: low = mask; break;
      }
      initial_arithmetic = trial ? 0x40 : 0x895; carry = low != 0;
      ordinary_carry = low == 0;
      initial = low | (0xdecafbad12340000ULL & ~mask);
      expected_low = (0ULL - low) & mask;
      expected_output = width == 32 ? expected_low : (initial & ~mask) | expected_low;
      expected_arithmetic = flags_without_carry(low, expected_low, sign) | carry;
      ordinary_expected_arithmetic = ((expected_arithmetic ^ 16UL) & ~1UL) | ordinary_carry;
      expected_receiver = receiver_input + carry; ordinary_expected_receiver = receiver_input + ordinary_carry;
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
      value_errors = obs.output != expected_output || obs.ordinary_output != expected_output;
      flag_errors = obs.armed_arithmetic != initial_arithmetic || obs.ordinary_armed != initial_arithmetic ||
                    obs.returned_arithmetic != expected_arithmetic || obs.ordinary_arithmetic != ordinary_expected_arithmetic;
      receiver_errors = obs.receiver_output != expected_receiver || obs.ordinary_receiver_output != ordinary_expected_receiver;
      difference = obs.returned_arithmetic ^ obs.ordinary_arithmetic;
      failures += !!(timeout || errors || value_errors || flag_errors || receiver_errors);
      values_equal += obs.output == obs.ordinary_output; cf_differences += !!(difference & 1);
      af_differences += !!(difference & 16); receiver_differences += obs.receiver_output != obs.ordinary_receiver_output; ++cases;
      /* Split records keep both suffixes below printk's record limit. */
      pr_info("PX3_NEG_CASE context=%u width=%u mode=%u trial=%u task_cpu=%u task_pc=%u cpu=%u pc=%u hard=%u irq_disabled=%u pf_disabled=%u cpu_after=%u pc_after=%u hard_after=%u irq_after=%u pf_after=%u initial=%llu receiver_input=%llu initial_arithmetic=%lu expected_output=%llu expected_arithmetic=%lu ordinary_expected_arithmetic=%lu expected_receiver=%llu ordinary_expected_receiver=%llu carry=%u ordinary_carry=%u\n",
              context, width, mode, trial, cpu, pc, obs.cpu, obs.pc, obs.hard,
              obs.irq_disabled, obs.pf_disabled, obs.cpu_after, obs.pc_after, obs.hard_after, obs.irq_after,
              obs.pf_after, initial, receiver_input, initial_arithmetic, expected_output, expected_arithmetic,
              ordinary_expected_arithmetic, expected_receiver, ordinary_expected_receiver, carry, ordinary_carry);
      pr_info("PX3_NEG_STATE context=%u width=%u mode=%u trial=%u output=%llu ordinary_output=%llu receiver_output=%llu ordinary_receiver_output=%llu armed_arithmetic=%lu ordinary_armed=%lu returned_arithmetic=%lu ordinary_arithmetic=%lu flag_difference=%u\n",
              context, width, mode, trial, obs.output, obs.ordinary_output, obs.receiver_output,
              obs.ordinary_receiver_output, obs.armed_arithmetic, obs.ordinary_armed,
              obs.returned_arithmetic, obs.ordinary_arithmetic, difference);
      pr_info("PX3_NEG_TAIL context=%u width=%u mode=%u trial=%u value_errors=%u flag_errors=%u receiver_errors=%u elapsed_ns=%llu ordinary_elapsed_ns=%llu wait_ns=%llu context_errors=%u timeout=%u\n",
              context, width, mode, trial, value_errors, flag_errors, receiver_errors,
              obs.elapsed_ns, obs.ordinary_elapsed_ns, wait_ns, errors, timeout);
      if (failures) goto finish;
     }
finish:
 pr_info("PX3_NEG_RESULT cases=%u interrupts=%u values_equal=%u cf_differences=%u af_differences=%u receiver_differences=%u failures=%u\n",
         cases, interrupts, values_equal, cf_differences, af_differences, receiver_differences, failures);
 complete(&done);
 while (!kthread_should_stop()) schedule_timeout_interruptible(HZ);
 return 0;
}

static int __init start(void)
{
 if (!boot_cpu_has(X86_FEATURE_LAHF_LM)) return -EOPNOTSUPP;
 hrtimer_setup(&timer, tick, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 worker_task = kthread_create(worker, NULL, "px3-neg");
 if (IS_ERR(worker_task)) return PTR_ERR(worker_task);
 kthread_bind(worker_task, 1);
 wake_up_process(worker_task); wait_for_completion(&done); kthread_stop(worker_task);
 return failures ? -EINVAL : 0;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: negation by subtraction versus complement/addition with carry consumer");
