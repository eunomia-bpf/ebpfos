// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: BEXTR versus a masked right shift and BZHI. */
#include <linux/module.h>
#include <linux/kthread.h>
#include <linux/completion.h>
#include <linux/hrtimer.h>
#include <linux/ktime.h>
#include <linux/uaccess.h>
#include <asm/cpufeature.h>

#define ARITHMETIC 0x8d5UL
#define BEXTR_FLAGS 0x841UL
#define BZHI_FLAGS 0x8c1UL
static struct task_struct *worker_task;
static DECLARE_COMPLETION(done);
static struct hrtimer timer;
static unsigned int delivered, width, failures, interrupts;
static unsigned int values_different, flags_different, same_value_flags_different, invalid_start_cases, clipped_length_cases;
static u64 initial, source_input, control_input, start_input, length_input;
static unsigned long initial_arithmetic;
struct observation {
 u64 output, folded_output, source_output, folded_source_output, control_output, folded_control_output, start_output, folded_start_output, length_output, folded_length_output;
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
  u64 result = initial, source = source_input, control = control_input, start = start_input, length = length_input, begin;
  unsigned long seed = ((initial_arithmetic & 0xff) << 8) | !!(initial_arithmetic & 0x800);
  unsigned long armed, returned;
  begin = ktime_get_ns();
#define EXECUTE(instruction) \
  asm volatile("addb $127, %%al\n\tsahf\n\tpushfq\n\tpopq %[armed]\n\t" \
               instruction "\n\tpushfq\n\tpopq %[returned]" \
               : [output] "+&r"(result), [source] "+&r"(source), [control] "+&r"(control), [start] "+&c"(start), [length] "+&r"(length), \
                 [armed] "=&r"(armed), [returned] "=&r"(returned), "+a"(seed) : : "memory", "cc")
  if (folded) {
   if (width == 32)
    EXECUTE("shrxl %k[start], %k[source], %k[output]\n\tbzhil %k[length], %k[output], %k[output]");
   else
    EXECUTE("shrxq %[start], %[source], %[output]\n\tbzhiq %[length], %[output], %[output]");
  } else {
   if (width == 32) EXECUTE("bextrl %k[control], %k[source], %k[output]");
   else EXECUTE("bextrq %[control], %[source], %[output]");
  }
#undef EXECUTE
  if (folded) {
   obs.folded_output = result; obs.folded_source_output = source; obs.folded_control_output = control; obs.folded_start_output = start; obs.folded_length_output = length;
   obs.folded_armed = armed & ARITHMETIC; obs.folded_arithmetic = returned & ARITHMETIC;
   obs.folded_elapsed_ns = ktime_get_ns() - begin;
  } else {
   obs.output = result; obs.source_output = source; obs.control_output = control; obs.start_output = start; obs.length_output = length;
   obs.armed_arithmetic = armed & ARITHMETIC; obs.returned_arithmetic = returned & ARITHMETIC;
   obs.elapsed_ns = ktime_get_ns() - begin;
  }
 }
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
 unsigned int context, width_slot, mode, range_slot, control_variant, trial, cases = 0;
 pr_info("PX3_BEXTR_SETUP online_cpus=%u forms=2 widths=2 modes=4 ranges=14 variants=2 trials=2 bmi1_supported=%u bmi2_supported=%u sahf_supported=%u\n",
         num_online_cpus(), boot_cpu_has(X86_FEATURE_BMI1), boot_cpu_has(X86_FEATURE_BMI2), boot_cpu_has(X86_FEATURE_LAHF_LM));
 for (context = 0; context < 2; ++context)
  for (width_slot = 0; width_slot < 2; ++width_slot)
   for (mode = 0; mode < 4; ++mode)
    for (range_slot = 0; range_slot < 14; ++range_slot)
     for (control_variant = 0; control_variant < 2; ++control_variant)
      for (trial = 0; trial < 2; ++trial) {
       unsigned int original_pc = preempt_count(), original_irq = irqs_disabled(), original_pf = pagefault_disabled();
       unsigned int cpu, pc, timeout = 0, errors, value_errors, flag_errors, source_errors, difference, value_difference;
       unsigned int start, length, shift_count, used, invalid_start, clipped_length;
       unsigned long expected_arithmetic, folded_expected_arithmetic;
       u64 begin, wait_ns = 0, mask, sign, source_low, shifted, expected_output, folded_expected_output;
       unsigned int ranges[14][2];
       width = 32U << width_slot; sign = 1ULL << (width - 1);
       mask = width == 64 ? ~0ULL : (1ULL << width) - 1;
       switch (mode) {
       case 0: source_low = 0; break;
       case 1: source_low = mask; break;
       case 2: source_low = sign; break;
       default: source_low = 0xaaaaaaaaaaaaaaaaULL & mask; break;
       }
       ranges[0][0] = 0; ranges[0][1] = 0;
       ranges[1][0] = 0; ranges[1][1] = 1;
       ranges[2][0] = 0; ranges[2][1] = width;
       ranges[3][0] = 0; ranges[3][1] = width + 1;
       ranges[4][0] = 0; ranges[4][1] = 255;
       ranges[5][0] = 1; ranges[5][1] = width;
       ranges[6][0] = width - 1; ranges[6][1] = 1;
       ranges[7][0] = width - 1; ranges[7][1] = 2;
       ranges[8][0] = width; ranges[8][1] = 1;
       ranges[9][0] = width; ranges[9][1] = width;
       ranges[10][0] = width + 1; ranges[10][1] = 1;
       ranges[11][0] = 255; ranges[11][1] = 255;
       ranges[12][0] = 127; ranges[12][1] = 0;
       ranges[13][0] = 255; ranges[13][1] = 0;
       start = ranges[range_slot][0]; length = ranges[range_slot][1];
       initial = 0xdecafbad12345678ULL;
       source_input = source_low | (0x123456789abc0000ULL & ~mask);
       control_input = (control_variant ? 0xfedcba9876540000ULL : 0x123456789abc0000ULL) | (length << 8) | start;
       start_input = 0x123456789abc0000ULL | start;
       length_input = 0xabcdef9876540000ULL | length;
       initial_arithmetic = trial ? 0x40 : 0x895;
       shift_count = start & (width - 1); invalid_start = start >= width;
       clipped_length = !invalid_start && length > width - start;
       expected_output = 0;
       if (!invalid_start && length) {
        used = min(length, width - start); shifted = source_low >> start;
        expected_output = used == 64 ? shifted : shifted & ((1ULL << used) - 1);
       }
       shifted = source_low >> shift_count;
       folded_expected_output = length >= width ? shifted : shifted & ((1ULL << length) - 1);
       expected_arithmetic = !expected_output << 6;
       folded_expected_arithmetic = (length >= width) | (!folded_expected_output << 6) | (!!(folded_expected_output & sign) << 7);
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
                     (obs.returned_arithmetic & BEXTR_FLAGS) != expected_arithmetic ||
                     (obs.folded_arithmetic & BZHI_FLAGS) != folded_expected_arithmetic;
       source_errors = obs.source_output != source_input || obs.folded_source_output != source_input ||
                       obs.control_output != control_input || obs.folded_control_output != control_input ||
                       obs.start_output != start_input || obs.folded_start_output != start_input ||
                       obs.length_output != length_input || obs.folded_length_output != length_input;
       difference = (obs.returned_arithmetic ^ obs.folded_arithmetic) & BEXTR_FLAGS;
       value_difference = obs.output != obs.folded_output;
       failures += !!(timeout || errors || value_errors || flag_errors || source_errors);
       values_different += value_difference; flags_different += !!difference;
       same_value_flags_different += !value_difference && !!difference;
       invalid_start_cases += invalid_start; clipped_length_cases += clipped_length; ++cases;
       /* Each printk record must fit the image's per-message text buffer. */
       pr_info("PX3_BEXTR_CASE context=%u width=%u mode=%u range_slot=%u control_variant=%u trial=%u task_cpu=%u task_pc=%u cpu=%u pc=%u hard=%u irq_disabled=%u pf_disabled=%u cpu_after=%u pc_after=%u hard_after=%u irq_after=%u pf_after=%u initial=%llu source_input=%llu control_input=%llu start_input=%llu length_input=%llu start_byte=%u length_byte=%u shift_count=%u source_output=%llu folded_source_output=%llu control_output=%llu folded_control_output=%llu start_output=%llu folded_start_output=%llu length_output=%llu folded_length_output=%llu\n",
               context, width, mode, range_slot, control_variant, trial, cpu, pc, obs.cpu, obs.pc, obs.hard,
               obs.irq_disabled, obs.pf_disabled, obs.cpu_after, obs.pc_after, obs.hard_after, obs.irq_after,
               obs.pf_after, initial, source_input, control_input, start_input, length_input, start, length,
               shift_count, obs.source_output, obs.folded_source_output, obs.control_output, obs.folded_control_output,
               obs.start_output, obs.folded_start_output, obs.length_output, obs.folded_length_output);
       pr_info("PX3_BEXTR_TAIL context=%u width=%u mode=%u range_slot=%u control_variant=%u trial=%u initial_arithmetic=%lu armed_arithmetic=%lu folded_armed=%lu output=%llu folded_output=%llu returned_arithmetic=%lu folded_arithmetic=%lu expected_output=%llu folded_expected_output=%llu expected_arithmetic=%lu folded_expected_arithmetic=%lu flag_mask=%lu folded_flag_mask=%lu flag_difference=%u value_difference=%u value_errors=%u flag_errors=%u source_errors=%u elapsed_ns=%llu folded_elapsed_ns=%llu wait_ns=%llu context_errors=%u timeout=%u\n",
               context, width, mode, range_slot, control_variant, trial, initial_arithmetic,
               obs.armed_arithmetic, obs.folded_armed, obs.output, obs.folded_output, obs.returned_arithmetic,
               obs.folded_arithmetic, expected_output, folded_expected_output, expected_arithmetic,
               folded_expected_arithmetic, BEXTR_FLAGS, BZHI_FLAGS, difference, value_difference, value_errors,
               flag_errors, source_errors, obs.elapsed_ns, obs.folded_elapsed_ns, wait_ns, errors, timeout);
       if (failures) goto finish;
      }
finish:
 pr_info("PX3_BEXTR_RESULT cases=%u interrupts=%u values_different=%u flags_different=%u same_value_flags_different=%u invalid_start_cases=%u clipped_length_cases=%u failures=%u\n",
         cases, interrupts, values_different, flags_different, same_value_flags_different, invalid_start_cases, clipped_length_cases, failures);
 complete(&done);
 while (!kthread_should_stop()) schedule_timeout_interruptible(HZ);
 return 0;
}

static int __init start(void)
{
 if (!boot_cpu_has(X86_FEATURE_LAHF_LM) || !boot_cpu_has(X86_FEATURE_BMI2) || !boot_cpu_has(X86_FEATURE_BMI1)) return -EOPNOTSUPP;
 hrtimer_setup(&timer, tick, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 worker_task = kthread_create(worker, NULL, "px3-bextr-range");
 if (IS_ERR(worker_task)) return PTR_ERR(worker_task);
 kthread_bind(worker_task, 1);
 wake_up_process(worker_task); wait_for_completion(&done); kthread_stop(worker_task);
 return failures ? -EINVAL : 0;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: BEXTR start/length versus SHRX and BZHI");
