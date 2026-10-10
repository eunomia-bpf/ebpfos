// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: BZHI versus a masked variable shift and AND. */
#include <linux/module.h>
#include <linux/kthread.h>
#include <linux/completion.h>
#include <linux/hrtimer.h>
#include <linux/ktime.h>
#include <linux/uaccess.h>
#include <asm/cpufeature.h>

#define ARITHMETIC 0x8d5UL
#define BZHI_FLAGS 0x8c1UL
#define AND_FLAGS 0x8c5UL
static struct task_struct *worker_task;
static DECLARE_COMPLETION(done);
static struct hrtimer timer;
static unsigned int delivered, width, failures, interrupts;
static unsigned int values_different, flags_different, same_value_flags_different, out_of_width_cases;
static u64 initial, source_input, count_input;
static unsigned long initial_arithmetic;
struct observation {
 u64 output, folded_output, source_output, folded_source_output, count_output, folded_count_output;
 u64 elapsed_ns, folded_elapsed_ns;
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
  u64 result = initial, source = source_input, count = count_input, begin;
  unsigned long seed = ((initial_arithmetic & 0xff) << 8) | !!(initial_arithmetic & 0x800);
  unsigned long armed, returned;
  begin = ktime_get_ns();
#define EXECUTE(instruction) \
  asm volatile("addb $127, %%al\n\tsahf\n\tpushfq\n\tpopq %[armed]\n\t" \
               instruction "\n\tpushfq\n\tpopq %[returned]" \
               : [output] "+&r"(result), [source] "+&r"(source), [count] "+&c"(count), \
                 [armed] "=&r"(armed), [returned] "=&r"(returned), "+a"(seed) : : "memory", "cc")
  if (folded) {
   if (width == 32)
    EXECUTE("movl $-1, %k[output]\n\tshlxl %k[count], %k[output], %k[output]\n\tnotl %k[output]\n\tandl %k[source], %k[output]");
   else
    EXECUTE("movq $-1, %[output]\n\tshlxq %[count], %[output], %[output]\n\tnotq %[output]\n\tandq %[source], %[output]");
  } else {
   if (width == 32) EXECUTE("bzhil %k[count], %k[source], %k[output]");
   else EXECUTE("bzhiq %[count], %[source], %[output]");
  }
#undef EXECUTE
  if (folded) {
   obs.folded_output = result; obs.folded_source_output = source; obs.folded_count_output = count;
   obs.folded_armed = armed & ARITHMETIC; obs.folded_arithmetic = returned & ARITHMETIC;
   obs.folded_elapsed_ns = ktime_get_ns() - begin;
  } else {
   obs.output = result; obs.source_output = source; obs.count_output = count;
   obs.armed_arithmetic = armed & ARITHMETIC; obs.returned_arithmetic = returned & ARITHMETIC;
   obs.elapsed_ns = ktime_get_ns() - begin;
  }
 }
 obs.cpu_after = raw_smp_processor_id(); obs.pc_after = preempt_count();
 obs.hard_after = in_hardirq(); obs.irq_after = irqs_disabled(); obs.pf_after = pagefault_disabled();
}

static unsigned long expected_flags(u64 result, u64 sign, unsigned int cf, unsigned int parity_defined)
{
 unsigned int parity = 0, bit;
 for (bit = 0; bit < 8; ++bit) parity ^= !!(result & (1ULL << bit));
 return cf | (!result << 6) | (!!(result & sign) << 7) | ((parity_defined && !parity) << 2);
}

static enum hrtimer_restart tick(struct hrtimer *unused)
{
 operate(); ++interrupts; smp_store_release(&delivered, 1);
 return HRTIMER_NORESTART;
}

static int worker(void *unused)
{
 unsigned int context, width_slot, mode, index_slot, trial, cases = 0;
 pr_info("PX3_BZHI_SETUP online_cpus=%u forms=2 widths=2 modes=6 indices=12 trials=2 bmi2_supported=%u sahf_supported=%u\n",
         num_online_cpus(), boot_cpu_has(X86_FEATURE_BMI2), boot_cpu_has(X86_FEATURE_LAHF_LM));
 for (context = 0; context < 2; ++context)
  for (width_slot = 0; width_slot < 2; ++width_slot)
   for (mode = 0; mode < 6; ++mode)
    for (index_slot = 0; index_slot < 12; ++index_slot)
     for (trial = 0; trial < 2; ++trial) {
      unsigned int original_pc = preempt_count(), original_irq = irqs_disabled(), original_pf = pagefault_disabled();
      unsigned int cpu, pc, timeout = 0, errors, value_errors, flag_errors, source_errors, difference, value_difference;
      unsigned int index, shift_count;
      unsigned long expected_arithmetic, folded_expected_arithmetic;
      u64 begin, wait_ns = 0, mask, sign, source_low, expected_output, folded_expected_output;
      unsigned int indices[12];
      width = 32U << width_slot; sign = 1ULL << (width - 1);
      mask = width == 64 ? ~0ULL : (1ULL << width) - 1;
      switch (mode) {
      case 0: source_low = 0; break;
      case 1: source_low = mask; break;
      case 2: source_low = sign; break;
      case 3: source_low = sign - 1; break;
      case 4: source_low = 0xaaaaaaaaaaaaaaaaULL & mask; break;
      default: source_low = 1; break;
      }
      indices[0] = 0; indices[1] = 1; indices[2] = width - 1; indices[3] = width;
      indices[4] = width + 1; indices[5] = 127; indices[6] = 255; indices[7] = 256;
      indices[8] = 257; indices[9] = 256 + width; indices[10] = 511; indices[11] = 512;
      initial = 0xdecafbad12345678ULL;
      source_input = source_low | (0x123456789abc0000ULL & ~mask);
      count_input = 0x123456789abc0000ULL | indices[index_slot];
      initial_arithmetic = trial ? 0x40 : 0x895;
      index = count_input & 255; shift_count = count_input & (width - 1);
      expected_output = index >= width ? source_low : source_low & ((1ULL << index) - 1);
      folded_expected_output = source_low & ((1ULL << shift_count) - 1);
      expected_arithmetic = expected_flags(expected_output, sign, index >= width, 0);
      folded_expected_arithmetic = expected_flags(folded_expected_output, sign, 0, 1);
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
      value_errors = obs.output != expected_output || obs.folded_output != folded_expected_output;
      flag_errors = obs.armed_arithmetic != initial_arithmetic || obs.folded_armed != initial_arithmetic ||
                    (obs.returned_arithmetic & BZHI_FLAGS) != expected_arithmetic ||
                    (obs.folded_arithmetic & AND_FLAGS) != folded_expected_arithmetic;
      source_errors = obs.source_output != source_input || obs.folded_source_output != source_input ||
                      obs.count_output != count_input || obs.folded_count_output != count_input;
      difference = (obs.returned_arithmetic ^ obs.folded_arithmetic) & BZHI_FLAGS;
      value_difference = obs.output != obs.folded_output;
      failures += !!(timeout || errors || value_errors || flag_errors || source_errors);
      values_different += value_difference; flags_different += !!difference;
      same_value_flags_different += !value_difference && !!difference; out_of_width_cases += index >= width; ++cases;
      pr_info("PX3_BZHI_CASE context=%u width=%u mode=%u index_slot=%u trial=%u task_cpu=%u task_pc=%u cpu=%u pc=%u hard=%u irq_disabled=%u pf_disabled=%u cpu_after=%u pc_after=%u hard_after=%u irq_after=%u pf_after=%u initial=%llu source_input=%llu count_input=%llu index_byte=%u shift_count=%u source_output=%llu folded_source_output=%llu count_output=%llu folded_count_output=%llu initial_arithmetic=%lu armed_arithmetic=%lu folded_armed=%lu output=%llu folded_output=%llu returned_arithmetic=%lu folded_arithmetic=%lu expected_output=%llu folded_expected_output=%llu expected_arithmetic=%lu folded_expected_arithmetic=%lu flag_mask=%lu folded_flag_mask=%lu flag_difference=%u value_difference=%u value_errors=%u flag_errors=%u source_errors=%u elapsed_ns=%llu folded_elapsed_ns=%llu wait_ns=%llu context_errors=%u timeout=%u\n",
              context, width, mode, index_slot, trial, cpu, pc, obs.cpu, obs.pc, obs.hard,
              obs.irq_disabled, obs.pf_disabled, obs.cpu_after, obs.pc_after, obs.hard_after, obs.irq_after,
              obs.pf_after, initial, source_input, count_input, index, shift_count, obs.source_output,
              obs.folded_source_output, obs.count_output, obs.folded_count_output, initial_arithmetic,
              obs.armed_arithmetic, obs.folded_armed, obs.output, obs.folded_output, obs.returned_arithmetic,
              obs.folded_arithmetic, expected_output, folded_expected_output, expected_arithmetic,
              folded_expected_arithmetic, BZHI_FLAGS, AND_FLAGS, difference, value_difference, value_errors,
              flag_errors, source_errors, obs.elapsed_ns, obs.folded_elapsed_ns, wait_ns, errors, timeout);
      if (failures) goto finish;
     }
finish:
 pr_info("PX3_BZHI_RESULT cases=%u interrupts=%u values_different=%u flags_different=%u same_value_flags_different=%u out_of_width_cases=%u failures=%u\n",
         cases, interrupts, values_different, flags_different, same_value_flags_different, out_of_width_cases, failures);
 complete(&done);
 while (!kthread_should_stop()) schedule_timeout_interruptible(HZ);
 return 0;
}

static int __init start(void)
{
 if (!boot_cpu_has(X86_FEATURE_LAHF_LM) || !boot_cpu_has(X86_FEATURE_BMI2)) return -EOPNOTSUPP;
 hrtimer_setup(&timer, tick, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 worker_task = kthread_create(worker, NULL, "px3-bzhi-index");
 if (IS_ERR(worker_task)) return PTR_ERR(worker_task);
 kthread_bind(worker_task, 1);
 wake_up_process(worker_task); wait_for_completion(&done); kthread_stop(worker_task);
 return failures ? -EINVAL : 0;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: BZHI index versus a masked shift and AND");
