// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: full unsigned/signed implicit-register multiply. */
#include <linux/module.h>
#include <linux/kthread.h>
#include <linux/completion.h>
#include <linux/hrtimer.h>
#include <linux/ktime.h>
#include <linux/uaccess.h>
#include <asm/cpufeature.h>

#define ARITHMETIC 0x8d5UL
#define DEFINED_FLAGS 0x801UL
static struct task_struct *worker_task;
static DECLARE_COMPLETION(done);
static struct hrtimer timer;
static unsigned int delivered, kind, width, failures, interrupts;
static unsigned int signed_high_nonzero_fits, signed_high_zero_overflows;
static u64 initial_a, initial_d, source_input;
static unsigned long initial_arithmetic;
struct observation {
 u64 output_a, output_d, source_output, elapsed_ns;
 unsigned long armed_arithmetic, returned_arithmetic;
 unsigned int cpu, pc, hard, irq_disabled, pf_disabled;
 unsigned int cpu_after, pc_after, hard_after, irq_after, pf_after;
};
static struct observation obs;

static void operate(void)
{
 u64 a, d = initial_d, source = source_input, begin;
 unsigned long seed = ((initial_arithmetic & 0xff) << 8) | !!(initial_arithmetic & 0x800);
 unsigned long armed, returned;
 obs.cpu = raw_smp_processor_id(); obs.pc = preempt_count(); obs.hard = in_hardirq();
 obs.irq_disabled = irqs_disabled(); obs.pf_disabled = pagefault_disabled();
 begin = ktime_get_ns();
 /* Seed with RAX, then restore the multiplicand using flag-preserving MOV.
  * The byte form writes AX and leaves the entire RDX input unchanged. */
#define PRODUCT(op, suffix, sr) \
 asm volatile("movq %[seed], %%rax\n\taddb $127, %%al\n\tsahf\n\t" \
              "movq %[input_a], %%rax\n\tpushfq\n\tpopq %[armed]\n\t" \
              op suffix " " sr "\n\tpushfq\n\tpopq %[returned]" \
              : "=&a"(a), "+&d"(d), [source] "+&r"(source), [armed] "=&r"(armed), \
                [returned] "=&r"(returned) : [seed] "r"(seed), [input_a] "r"(initial_a) : "memory", "cc")
 switch (width) {
 case 8:
  if (kind) PRODUCT("imul", "b", "%b[source]");
  else PRODUCT("mul", "b", "%b[source]");
  break;
 case 16:
  if (kind) PRODUCT("imul", "w", "%w[source]");
  else PRODUCT("mul", "w", "%w[source]");
  break;
 case 32:
  if (kind) PRODUCT("imul", "l", "%k[source]");
  else PRODUCT("mul", "l", "%k[source]");
  break;
 default:
  if (kind) PRODUCT("imul", "q", "%[source]");
  else PRODUCT("mul", "q", "%[source]");
  break;
 }
#undef PRODUCT
 obs.elapsed_ns = ktime_get_ns() - begin;
 obs.output_a = a; obs.output_d = d; obs.source_output = source;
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
 unsigned int context, width_slot, mode, trial, cases = 0;
 pr_info("PX3_PRODUCT_SETUP online_cpus=%u forms=2 widths=4 modes=10 trials=2 sahf_supported=%u\n",
         num_online_cpus(), boot_cpu_has(X86_FEATURE_LAHF_LM));
 for (context = 0; context < 2; ++context)
  for (kind = 0; kind < 2; ++kind)
   for (width_slot = 0; width_slot < 4; ++width_slot)
    for (mode = 0; mode < 10; ++mode)
     for (trial = 0; trial < 2; ++trial) {
      unsigned int original_pc = preempt_count(), original_irq = irqs_disabled(), original_pf = pagefault_disabled();
      unsigned int cpu, pc, timeout = 0, errors, overflow, value_errors, flag_errors, source_errors;
      unsigned long expected_arithmetic;
      u64 begin, wait_ns = 0, mask, sign, low, source_low, expected_low, expected_high, expected_a, expected_d;
      u64 low_product, high_product;
      unsigned __int128 product;
      width = 8U << width_slot; sign = 1ULL << (width - 1);
      mask = width == 64 ? ~0ULL : (1ULL << width) - 1;
      switch (mode) {
      case 0: low = 0; source_low = mask; break;
      case 1: low = mask; source_low = 1; break;
      case 2: low = mask; source_low = mask; break;
      case 3: low = sign; source_low = 1; break;
      case 4: low = sign; source_low = 2; break;
      case 5: low = sign - 1; source_low = 2; break;
      case 6: low = 3; source_low = 5; break;
      case 7: low = sign - 1; source_low = sign - 1; break;
      case 8: low = 1; source_low = mask; break;
      default: low = mask; source_low = 2; break;
      }
      product = (unsigned __int128)low * source_low;
      expected_low = (u64)product & mask; expected_high = (u64)(product >> width) & mask;
      if (kind) {
       /* Convert unsigned high half into the signed full-product high half. */
       if (low & sign) expected_high = (expected_high - source_low) & mask;
       if (source_low & sign) expected_high = (expected_high - low) & mask;
       overflow = expected_high != (expected_low & sign ? mask : 0);
      } else overflow = !!expected_high;
      initial_a = low | (0xdecafbad12345600ULL & ~mask);
      initial_d = 0xabcdef0987654321ULL;
      source_input = source_low | (0x123456789abc0000ULL & ~mask);
      initial_arithmetic = trial ? 0x40 : 0x895;
      if (width == 8) {
       expected_a = (initial_a & ~0xffffULL) | expected_low | (expected_high << 8);
       expected_d = initial_d;
      } else if (width == 16) {
       expected_a = (initial_a & ~mask) | expected_low;
       expected_d = (initial_d & ~mask) | expected_high;
      } else { expected_a = expected_low; expected_d = expected_high; }
      expected_arithmetic = overflow ? DEFINED_FLAGS : 0;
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
      low_product = obs.output_a & mask;
      high_product = width == 8 ? (obs.output_a >> 8) & mask : obs.output_d & mask;
      value_errors = obs.output_a != expected_a || obs.output_d != expected_d;
      flag_errors = obs.armed_arithmetic != initial_arithmetic ||
                    ((obs.returned_arithmetic ^ expected_arithmetic) & DEFINED_FLAGS);
      source_errors = obs.source_output != source_input;
      failures += !!(timeout || errors || value_errors || flag_errors || source_errors);
      signed_high_nonzero_fits += kind && high_product && !overflow;
      signed_high_zero_overflows += kind && !high_product && overflow; ++cases;
      pr_info("PX3_PRODUCT_CASE context=%u kind=%u width=%u mode=%u trial=%u task_cpu=%u task_pc=%u cpu=%u pc=%u hard=%u irq_disabled=%u pf_disabled=%u cpu_after=%u pc_after=%u hard_after=%u irq_after=%u pf_after=%u initial_a=%llu initial_d=%llu source_input=%llu source_output=%llu output_a=%llu output_d=%llu low_product=%llu high_product=%llu initial_arithmetic=%lu armed_arithmetic=%lu returned_arithmetic=%lu flag_mask=%lu expected_a=%llu expected_d=%llu expected_low=%llu expected_high=%llu expected_overflow=%u expected_arithmetic=%lu value_errors=%u flag_errors=%u source_errors=%u elapsed_ns=%llu wait_ns=%llu context_errors=%u timeout=%u\n",
              context, kind, width, mode, trial, cpu, pc, obs.cpu, obs.pc, obs.hard,
              obs.irq_disabled, obs.pf_disabled, obs.cpu_after, obs.pc_after, obs.hard_after, obs.irq_after,
              obs.pf_after, initial_a, initial_d, source_input, obs.source_output, obs.output_a, obs.output_d,
              low_product, high_product, initial_arithmetic, obs.armed_arithmetic, obs.returned_arithmetic,
              DEFINED_FLAGS, expected_a, expected_d, expected_low, expected_high, overflow, expected_arithmetic,
              value_errors, flag_errors, source_errors, obs.elapsed_ns, wait_ns, errors, timeout);
      if (failures) goto finish;
     }
finish:
 pr_info("PX3_PRODUCT_RESULT cases=%u interrupts=%u signed_high_nonzero_fits=%u signed_high_zero_overflows=%u failures=%u\n",
         cases, interrupts, signed_high_nonzero_fits, signed_high_zero_overflows, failures);
 complete(&done);
 while (!kthread_should_stop()) schedule_timeout_interruptible(HZ);
 return 0;
}

static int __init start(void)
{
 if (!boot_cpu_has(X86_FEATURE_LAHF_LM)) return -EOPNOTSUPP;
 hrtimer_setup(&timer, tick, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 worker_task = kthread_create(worker, NULL, "px3-mul-product");
 if (IS_ERR(worker_task)) return PTR_ERR(worker_task);
 kthread_bind(worker_task, 1);
 wake_up_process(worker_task); wait_for_completion(&done); kthread_stop(worker_task);
 return failures ? -EINVAL : 0;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: full signed/unsigned multiply products and overflow");
