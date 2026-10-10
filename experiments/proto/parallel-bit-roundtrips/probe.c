// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: parallel bit operations and their two projections. */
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
static unsigned int scatter_losses, gather_losses, zero_results_with_zf_clear, nonzero_results_with_zf_set;
static u64 initial, source_input, mask_input;
static unsigned long initial_arithmetic;
struct observation {
 u64 output[4], source[4], mask[4], elapsed[4];
 unsigned long armed[4], returned[4];
 unsigned int cpu, pc, hard, irq_disabled, pf_disabled;
 unsigned int cpu_after, pc_after, hard_after, irq_after, pf_after;
};
static struct observation obs;

static void operate(void)
{
 unsigned int kind;
 obs.cpu = raw_smp_processor_id(); obs.pc = preempt_count(); obs.hard = in_hardirq();
 obs.irq_disabled = irqs_disabled(); obs.pf_disabled = pagefault_disabled();
 for (kind = 0; kind < 4; ++kind) {
  u64 result = initial, source = source_input, mask = mask_input, begin;
  unsigned long seed = ((initial_arithmetic & 0xff) << 8) | !!(initial_arithmetic & 0x800);
  unsigned long armed, returned;
  begin = ktime_get_ns();
#define EXECUTE(instruction) \
  asm volatile("addb $127, %%al\n\tsahf\n\tpushfq\n\tpopq %[armed]\n\t" \
               instruction "\n\tpushfq\n\tpopq %[returned]" \
               : [output] "+&r"(result), [source] "+&r"(source), [mask] "+&r"(mask), \
                 [armed] "=&r"(armed), [returned] "=&r"(returned), "+a"(seed) : : "memory", "cc")
  if (width == 32) {
   switch (kind) {
   case 0: EXECUTE("pextl %k[mask], %k[source], %k[output]"); break;
   case 1: EXECUTE("pdepl %k[mask], %k[source], %k[output]"); break;
   case 2: EXECUTE("pextl %k[mask], %k[source], %k[output]\n\tpdepl %k[mask], %k[output], %k[output]"); break;
   default: EXECUTE("pdepl %k[mask], %k[source], %k[output]\n\tpextl %k[mask], %k[output], %k[output]"); break;
   }
  } else {
   switch (kind) {
   case 0: EXECUTE("pextq %[mask], %[source], %[output]"); break;
   case 1: EXECUTE("pdepq %[mask], %[source], %[output]"); break;
   case 2: EXECUTE("pextq %[mask], %[source], %[output]\n\tpdepq %[mask], %[output], %[output]"); break;
   default: EXECUTE("pdepq %[mask], %[source], %[output]\n\tpextq %[mask], %[output], %[output]"); break;
   }
  }
#undef EXECUTE
  obs.output[kind] = result; obs.source[kind] = source; obs.mask[kind] = mask;
  obs.armed[kind] = armed & ARITHMETIC; obs.returned[kind] = returned & ARITHMETIC;
  obs.elapsed[kind] = ktime_get_ns() - begin;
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
 unsigned int context, width_slot, mode, mask_slot, trial, cases = 0;
 pr_info("PX3_BITS_SETUP online_cpus=%u forms=4 widths=2 modes=6 masks=8 trials=2 bmi2_supported=%u sahf_supported=%u\n",
         num_online_cpus(), boot_cpu_has(X86_FEATURE_BMI2), boot_cpu_has(X86_FEATURE_LAHF_LM));
 for (context = 0; context < 2; ++context)
  for (width_slot = 0; width_slot < 2; ++width_slot)
   for (mode = 0; mode < 6; ++mode)
    for (mask_slot = 0; mask_slot < 8; ++mask_slot)
     for (trial = 0; trial < 2; ++trial) {
      unsigned int original_pc = preempt_count(), original_irq = irqs_disabled(), original_pf = pagefault_disabled();
      unsigned int cpu, pc, timeout = 0, errors, value_errors = 0, flag_errors = 0, source_errors = 0;
      unsigned int bit, population = 0, kind, scatter_loss, gather_loss;
      u64 begin, wait_ns = 0, word_mask, sign, source_low, mask_low, compact_mask, expected[4] = {0};
      width = 32U << width_slot; sign = 1ULL << (width - 1);
      word_mask = width == 64 ? ~0ULL : (1ULL << width) - 1;
      switch (mode) {
      case 0: source_low = 0; break;
      case 1: source_low = 1; break;
      case 2: source_low = word_mask; break;
      case 3: source_low = sign; break;
      case 4: source_low = 0xaaaaaaaaaaaaaaaaULL & word_mask; break;
      default: source_low = 0x0123456789abcdefULL & word_mask; break;
      }
      switch (mask_slot) {
      case 0: mask_low = 0; break;
      case 1: mask_low = 1; break;
      case 2: mask_low = sign; break;
      case 3: mask_low = 255; break;
      case 4: mask_low = 0xaaaaaaaaaaaaaaaaULL & word_mask; break;
      case 5: mask_low = (1ULL << (width / 2)) - 1; break;
      case 6: mask_low = word_mask ^ ((1ULL << (width / 2)) - 1); break;
      default: mask_low = word_mask; break;
      }
      initial = 0xdecafbad12345678ULL;
      source_input = source_low | (0x123456789abc0000ULL & ~word_mask);
      mask_input = mask_low | (0xfedcba9876540000ULL & ~word_mask);
      initial_arithmetic = trial ? 0x40 : 0x895;
      for (bit = 0; bit < width; ++bit)
       if (mask_low & (1ULL << bit)) {
        if (source_low & (1ULL << bit)) expected[0] |= 1ULL << population;
        if (source_low & (1ULL << population)) expected[1] |= 1ULL << bit;
        ++population;
       }
      compact_mask = population == 64 ? ~0ULL : (1ULL << population) - 1;
      expected[2] = source_low & mask_low; expected[3] = source_low & compact_mask;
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
      for (kind = 0; kind < 4; ++kind) {
       value_errors += obs.output[kind] != expected[kind];
       flag_errors += obs.armed[kind] != initial_arithmetic || obs.returned[kind] != initial_arithmetic;
       source_errors += obs.source[kind] != source_input || obs.mask[kind] != mask_input;
       zero_results_with_zf_clear += !obs.output[kind] && !(obs.returned[kind] & 64);
       nonzero_results_with_zf_set += !!obs.output[kind] && !!(obs.returned[kind] & 64);
      }
      scatter_loss = obs.output[2] != source_low; gather_loss = obs.output[3] != source_low;
      scatter_losses += scatter_loss; gather_losses += gather_loss;
      failures += !!(timeout || errors || value_errors || flag_errors || source_errors); ++cases;
      /* Separate metadata, values and flags/timings fit the per-record limit. */
      pr_info("PX3_BITS_CASE context=%u width=%u mode=%u mask_slot=%u trial=%u task_cpu=%u task_pc=%u cpu=%u pc=%u hard=%u irq_disabled=%u pf_disabled=%u cpu_after=%u pc_after=%u hard_after=%u irq_after=%u pf_after=%u initial=%llu source_input=%llu mask_input=%llu source_low=%llu mask_low=%llu population=%u compact_mask=%llu initial_arithmetic=%lu expected0=%llu expected1=%llu expected2=%llu expected3=%llu scatter_loses_value=%u gather_loses_value=%u\n",
              context, width, mode, mask_slot, trial, cpu, pc, obs.cpu, obs.pc, obs.hard,
              obs.irq_disabled, obs.pf_disabled, obs.cpu_after, obs.pc_after, obs.hard_after, obs.irq_after,
              obs.pf_after, initial, source_input, mask_input, source_low, mask_low, population, compact_mask,
              initial_arithmetic, expected[0], expected[1], expected[2], expected[3], scatter_loss, gather_loss);
      pr_info("PX3_BITS_STATE context=%u width=%u mode=%u mask_slot=%u trial=%u output0=%llu output1=%llu output2=%llu output3=%llu source0=%llu source1=%llu source2=%llu source3=%llu mask0=%llu mask1=%llu mask2=%llu mask3=%llu\n",
              context, width, mode, mask_slot, trial, obs.output[0], obs.output[1], obs.output[2], obs.output[3],
              obs.source[0], obs.source[1], obs.source[2], obs.source[3], obs.mask[0], obs.mask[1], obs.mask[2], obs.mask[3]);
      pr_info("PX3_BITS_TAIL context=%u width=%u mode=%u mask_slot=%u trial=%u armed0=%lu armed1=%lu armed2=%lu armed3=%lu returned0=%lu returned1=%lu returned2=%lu returned3=%lu elapsed0=%llu elapsed1=%llu elapsed2=%llu elapsed3=%llu value_errors=%u flag_errors=%u source_errors=%u wait_ns=%llu context_errors=%u timeout=%u\n",
              context, width, mode, mask_slot, trial, obs.armed[0], obs.armed[1], obs.armed[2], obs.armed[3],
              obs.returned[0], obs.returned[1], obs.returned[2], obs.returned[3], obs.elapsed[0], obs.elapsed[1],
              obs.elapsed[2], obs.elapsed[3], value_errors, flag_errors, source_errors, wait_ns, errors, timeout);
      if (failures) goto finish;
     }
finish:
 pr_info("PX3_BITS_RESULT cases=%u interrupts=%u scatter_losses=%u gather_losses=%u zero_results_with_zf_clear=%u nonzero_results_with_zf_set=%u failures=%u\n",
         cases, interrupts, scatter_losses, gather_losses, zero_results_with_zf_clear, nonzero_results_with_zf_set, failures);
 complete(&done);
 while (!kthread_should_stop()) schedule_timeout_interruptible(HZ);
 return 0;
}

static int __init start(void)
{
 if (!boot_cpu_has(X86_FEATURE_LAHF_LM) || !boot_cpu_has(X86_FEATURE_BMI2)) return -EOPNOTSUPP;
 hrtimer_setup(&timer, tick, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 worker_task = kthread_create(worker, NULL, "px3-bit-project");
 if (IS_ERR(worker_task)) return PTR_ERR(worker_task);
 kthread_bind(worker_task, 1);
 wake_up_process(worker_task); wait_for_completion(&done); kthread_stop(worker_task);
 return failures ? -EINVAL : 0;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: parallel bit extract/deposit round-trip projections");
