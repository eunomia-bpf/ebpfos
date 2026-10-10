// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: MULX inputs and overlapping destination registers. */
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
static unsigned int delivered, form, width, failures, interrupts;
static unsigned int same_destination_cases, distinguishing_high_cases;
static u64 initial_d, initial_s, initial_l, initial_h;
static unsigned long initial_arithmetic;
struct observation {
 u64 output_d, output_s, output_l, output_h, elapsed_ns;
 unsigned long armed_arithmetic, returned_arithmetic;
 unsigned int cpu, pc, hard, irq_disabled, pf_disabled;
 unsigned int cpu_after, pc_after, hard_after, irq_after, pf_after;
};
static struct observation obs;

static void operate(void)
{
 u64 begin;
 obs.cpu = raw_smp_processor_id(); obs.pc = preempt_count(); obs.hard = in_hardirq();
 obs.irq_disabled = irqs_disabled(); obs.pf_disabled = pagefault_disabled();
 begin = ktime_get_ns();
 {
  /* Bind only after the clock call; no call separates bindings and ASM. */
  register u64 d asm("rdx") = initial_d;
  register u64 s asm("r10") = initial_s;
  register u64 l asm("r8") = initial_l;
  register u64 h asm("r9") = initial_h;
  unsigned long seed = ((initial_arithmetic & 0xff) << 8) | !!(initial_arithmetic & 0x800);
  unsigned long armed, returned;
#define MULX(instruction) \
  asm volatile("addb $127, %%al\n\tsahf\n\tpushfq\n\tpopq %[armed]\n\t" \
               instruction "\n\tpushfq\n\tpopq %[returned]" \
               : [d] "+&r"(d), [s] "+&r"(s), [l] "+&r"(l), [h] "+&r"(h), \
                 [armed] "=&r"(armed), [returned] "=&r"(returned), "+a"(seed) : : "memory", "cc")
#define SELECT(low, high) \
  do { \
   if (width == 32) MULX("mulxl %k[s], %k[" low "], %k[" high "]"); \
   else MULX("mulxq %[s], %[" low "], %[" high "]"); \
  } while (0)
  /* AT&T order is source, low destination, high destination. */
  switch (form) {
  case 0: SELECT("l", "h"); break;
  case 1: SELECT("l", "l"); break;
  case 2: SELECT("d", "h"); break;
  case 3: SELECT("l", "d"); break;
  case 4: SELECT("s", "h"); break;
  case 5: SELECT("l", "s"); break;
  case 6: SELECT("s", "s"); break;
  default: SELECT("d", "d"); break;
  }
#undef SELECT
#undef MULX
  obs.output_d = d; obs.output_s = s; obs.output_l = l; obs.output_h = h;
  obs.armed_arithmetic = armed & ARITHMETIC; obs.returned_arithmetic = returned & ARITHMETIC;
 }
 obs.elapsed_ns = ktime_get_ns() - begin;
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
 pr_info("PX3_MULX_SETUP online_cpus=%u forms=8 widths=2 modes=8 trials=2 bmi2_supported=%u sahf_supported=%u\n",
         num_online_cpus(), boot_cpu_has(X86_FEATURE_BMI2), boot_cpu_has(X86_FEATURE_LAHF_LM));
 for (context = 0; context < 2; ++context)
  for (form = 0; form < 8; ++form)
   for (width_slot = 0; width_slot < 2; ++width_slot)
    for (mode = 0; mode < 8; ++mode)
     for (trial = 0; trial < 2; ++trial) {
      unsigned int original_pc = preempt_count(), original_irq = irqs_disabled(), original_pf = pagefault_disabled();
      unsigned int cpu, pc, timeout = 0, errors, value_errors, flag_errors, aliases, distinguishing;
      u64 begin, wait_ns = 0, mask, sign, a, b, low, high, expected[4];
      unsigned int low_slot, high_slot;
      unsigned __int128 product;
      width = 32U << width_slot; sign = 1ULL << (width - 1);
      mask = width == 64 ? ~0ULL : (1ULL << width) - 1;
      switch (mode) {
      case 0: a = 0; b = mask; break;
      case 1: a = mask; b = 1; break;
      case 2: a = mask; b = mask; break;
      case 3: a = sign; b = 1; break;
      case 4: a = sign; b = 2; break;
      case 5: a = sign - 1; b = 2; break;
      case 6: a = 3; b = 5; break;
      default: a = sign - 1; b = sign - 1; break;
      }
      initial_d = a | (0xdefaced012340000ULL & ~mask);
      initial_s = b | (0x123456789abc0000ULL & ~mask);
      initial_l = 0xdecafbad12345678ULL; initial_h = 0xabcdef0987654321ULL;
      initial_arithmetic = trial ? 0x40 : 0x895;
      product = (unsigned __int128)a * b;
      low = (u64)product & mask; high = (u64)(product >> width) & mask;
      /* Slots d=0, s=1, l=2, h=3. All product bits use old inputs. */
      expected[0] = initial_d; expected[1] = initial_s; expected[2] = initial_l; expected[3] = initial_h;
      switch (form) {
      case 0: low_slot = 2; high_slot = 3; break;
      case 1: low_slot = 2; high_slot = 2; break;
      case 2: low_slot = 0; high_slot = 3; break;
      case 3: low_slot = 2; high_slot = 0; break;
      case 4: low_slot = 1; high_slot = 3; break;
      case 5: low_slot = 2; high_slot = 1; break;
      case 6: low_slot = 1; high_slot = 1; break;
      default: low_slot = 0; high_slot = 0; break;
      }
      expected[low_slot] = low; expected[high_slot] = high;
      aliases = low_slot == high_slot; distinguishing = aliases && low != high;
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
      value_errors = obs.output_d != expected[0] || obs.output_s != expected[1] ||
                     obs.output_l != expected[2] || obs.output_h != expected[3];
      flag_errors = obs.armed_arithmetic != initial_arithmetic || obs.returned_arithmetic != initial_arithmetic;
      failures += !!(timeout || errors || value_errors || flag_errors);
      same_destination_cases += aliases; distinguishing_high_cases += distinguishing; ++cases;
      pr_info("PX3_MULX_CASE context=%u form=%u width=%u mode=%u trial=%u task_cpu=%u task_pc=%u cpu=%u pc=%u hard=%u irq_disabled=%u pf_disabled=%u cpu_after=%u pc_after=%u hard_after=%u irq_after=%u pf_after=%u initial_d=%llu initial_s=%llu initial_l=%llu initial_h=%llu output_d=%llu output_s=%llu output_l=%llu output_h=%llu expected_low=%llu expected_high=%llu expected_d=%llu expected_s=%llu expected_l=%llu expected_h=%llu initial_arithmetic=%lu armed_arithmetic=%lu returned_arithmetic=%lu both_destinations_alias=%u distinguishes_high=%u value_errors=%u flag_errors=%u elapsed_ns=%llu wait_ns=%llu context_errors=%u timeout=%u\n",
              context, form, width, mode, trial, cpu, pc, obs.cpu, obs.pc, obs.hard,
              obs.irq_disabled, obs.pf_disabled, obs.cpu_after, obs.pc_after, obs.hard_after, obs.irq_after,
              obs.pf_after, initial_d, initial_s, initial_l, initial_h, obs.output_d, obs.output_s, obs.output_l,
              obs.output_h, low, high, expected[0], expected[1], expected[2], expected[3], initial_arithmetic,
              obs.armed_arithmetic, obs.returned_arithmetic, aliases, distinguishing, value_errors, flag_errors,
              obs.elapsed_ns, wait_ns, errors, timeout);
      if (failures) goto finish;
     }
finish:
 pr_info("PX3_MULX_RESULT cases=%u interrupts=%u same_destination_cases=%u distinguishing_high_cases=%u failures=%u\n",
         cases, interrupts, same_destination_cases, distinguishing_high_cases, failures);
 complete(&done);
 while (!kthread_should_stop()) schedule_timeout_interruptible(HZ);
 return 0;
}

static int __init start(void)
{
 if (!boot_cpu_has(X86_FEATURE_LAHF_LM) || !boot_cpu_has(X86_FEATURE_BMI2)) return -EOPNOTSUPP;
 hrtimer_setup(&timer, tick, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 worker_task = kthread_create(worker, NULL, "px3-mulx-alias");
 if (IS_ERR(worker_task)) return PTR_ERR(worker_task);
 kthread_bind(worker_task, 1);
 wake_up_process(worker_task); wait_for_completion(&done); kthread_stop(worker_task);
 return failures ? -EINVAL : 0;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: MULX overlapping register reads and writes");
