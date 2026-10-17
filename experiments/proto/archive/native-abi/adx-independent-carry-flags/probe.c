// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: independent ADCX/ADOX state in both instruction orders. */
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
static unsigned int delivered, order, width, failures, interrupts;
static unsigned int of_signed_differences, preserved_zf_nonzero;
static u64 initial_x, initial_o, source_x, source_o;
static unsigned long initial_arithmetic;
struct observation {
 u64 output_x, output_o, source_x_after, source_o_after, elapsed_ns;
 unsigned long armed_arithmetic, middle_arithmetic, returned_arithmetic;
 unsigned int cpu, pc, hard, irq_disabled, pf_disabled;
 unsigned int cpu_after, pc_after, hard_after, irq_after, pf_after;
};
static struct observation obs;

static void operate(void)
{
 u64 x = initial_x, o = initial_o, sx = source_x, so = source_o, begin;
 unsigned long seed = ((initial_arithmetic & 0xff) << 8) | !!(initial_arithmetic & 0x800);
 unsigned long armed, middle, returned;
 obs.cpu = raw_smp_processor_id(); obs.pc = preempt_count(); obs.hard = in_hardirq();
 obs.irq_disabled = irqs_disabled(); obs.pf_disabled = pagefault_disabled();
 begin = ktime_get_ns();
 /* PUSH/POP do not change flags between the two additions. */
#define PAIR(first, second) \
 asm volatile("addb $127, %%al\n\tsahf\n\tpushfq\n\tpopq %[armed]\n\t" \
              first "\n\tpushfq\n\tpopq %[middle]\n\t" \
              second "\n\tpushfq\n\tpopq %[returned]" \
              : [x] "+&r"(x), [o] "+&r"(o), [sx] "+&r"(sx), [so] "+&r"(so), \
                [armed] "=&r"(armed), [middle] "=&r"(middle), [returned] "=&r"(returned), "+a"(seed) \
              : : "memory", "cc")
 if (width == 32) {
  if (order) PAIR("adoxl %k[so], %k[o]", "adcxl %k[sx], %k[x]");
  else PAIR("adcxl %k[sx], %k[x]", "adoxl %k[so], %k[o]");
 } else {
  if (order) PAIR("adoxq %[so], %[o]", "adcxq %[sx], %[x]");
  else PAIR("adcxq %[sx], %[x]", "adoxq %[so], %[o]");
 }
#undef PAIR
 obs.elapsed_ns = ktime_get_ns() - begin;
 obs.output_x = x; obs.output_o = o; obs.source_x_after = sx; obs.source_o_after = so;
 obs.armed_arithmetic = armed & ARITHMETIC; obs.middle_arithmetic = middle & ARITHMETIC;
 obs.returned_arithmetic = returned & ARITHMETIC;
 obs.cpu_after = raw_smp_processor_id(); obs.pc_after = preempt_count();
 obs.hard_after = in_hardirq(); obs.irq_after = irqs_disabled(); obs.pf_after = pagefault_disabled();
}

static void inputs(unsigned int mode, u64 mask, u64 sign, u64 *a, u64 *b)
{
 switch (mode) {
 case 0: *a = 0; *b = 0; break;
 case 1: *a = 0; *b = mask; break;
 case 2: *a = mask; *b = 0; break;
 case 3: *a = mask; *b = 1; break;
 case 4: *a = sign - 1; *b = 1; break;
 case 5: *a = sign; *b = sign; break;
 case 6: *a = mask; *b = mask; break;
 default: *a = sign; *b = mask; break;
 }
}

static unsigned int carry_out(u64 a, u64 b, unsigned int carry, u64 mask)
{
 u64 intermediate = (a + b) & mask, result = (intermediate + carry) & mask;
 return intermediate < a || result < intermediate;
}

static enum hrtimer_restart tick(struct hrtimer *unused)
{
 operate(); ++interrupts; smp_store_release(&delivered, 1);
 return HRTIMER_NORESTART;
}

static int worker(void *unused)
{
 static const unsigned long seeds[] = { 0x40, 0x95, 0x894, 0x8d5 };
 unsigned int context, width_slot, mode, trial, cases = 0;
 pr_info("PX3_ADX_SETUP online_cpus=%u forms=2 widths=2 modes=8 trials=4 orders=2 adx_supported=%u sahf_supported=%u\n",
         num_online_cpus(), boot_cpu_has(X86_FEATURE_ADX), boot_cpu_has(X86_FEATURE_LAHF_LM));
 for (context = 0; context < 2; ++context)
  for (order = 0; order < 2; ++order)
   for (width_slot = 0; width_slot < 2; ++width_slot)
    for (mode = 0; mode < 8; ++mode)
     for (trial = 0; trial < 4; ++trial) {
      unsigned int original_pc = preempt_count(), original_irq = irqs_disabled(), original_pf = pagefault_disabled();
      unsigned int cpu, pc, timeout = 0, errors, cf, of, cx, co, signed_overflow, value_errors, flag_errors, source_errors;
      unsigned long expected_middle, expected_arithmetic;
      u64 begin, wait_ns = 0, mask, sign, ax, bx, ao, bo, rx, ro, expected_x, expected_o;
      width = 32U << width_slot; sign = 1ULL << (width - 1);
      mask = width == 64 ? ~0ULL : (1ULL << width) - 1;
      inputs(mode, mask, sign, &ax, &bx); inputs((mode + 3) % 8, mask, sign, &ao, &bo);
      initial_x = ax | (0xdecafbad12340000ULL & ~mask);
      initial_o = ao | (0xabcdef0912340000ULL & ~mask);
      source_x = bx | (0x123456789abc0000ULL & ~mask);
      source_o = bo | (0xfedcba9876540000ULL & ~mask);
      initial_arithmetic = seeds[trial]; cf = initial_arithmetic & 1; of = !!(initial_arithmetic & 0x800);
      rx = (ax + bx + cf) & mask; ro = (ao + bo + of) & mask;
      expected_x = rx; expected_o = ro; /* Both supported widths write the full destination. */
      cx = carry_out(ax, bx, cf, mask); co = carry_out(ao, bo, of, mask);
      signed_overflow = !!((~(ao ^ bo) & (ao ^ ro)) & sign);
      expected_middle = order ? (initial_arithmetic & ~0x800UL) | (co << 11) :
                               (initial_arithmetic & ~1UL) | cx;
      expected_arithmetic = (initial_arithmetic & ~0x801UL) | cx | (co << 11);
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
      value_errors = obs.output_x != expected_x || obs.output_o != expected_o;
      flag_errors = obs.armed_arithmetic != initial_arithmetic || obs.middle_arithmetic != expected_middle ||
                    obs.returned_arithmetic != expected_arithmetic;
      source_errors = obs.source_x_after != source_x || obs.source_o_after != source_o;
      failures += !!(timeout || errors || value_errors || flag_errors || source_errors);
      of_signed_differences += co != signed_overflow;
      preserved_zf_nonzero += !!(obs.returned_arithmetic & 0x40) && obs.output_x && obs.output_o;
      ++cases;
      pr_info("PX3_ADX_CASE context=%u order=%u width=%u mode=%u trial=%u task_cpu=%u task_pc=%u cpu=%u pc=%u hard=%u irq_disabled=%u pf_disabled=%u cpu_after=%u pc_after=%u hard_after=%u irq_after=%u pf_after=%u initial_x=%llu initial_o=%llu source_x=%llu source_o=%llu source_x_after=%llu source_o_after=%llu output_x=%llu output_o=%llu initial_arithmetic=%lu armed_arithmetic=%lu middle_arithmetic=%lu returned_arithmetic=%lu expected_x=%llu expected_o=%llu expected_middle=%lu expected_arithmetic=%lu cf_in=%u of_in=%u carry_x=%u carry_o=%u signed_overflow_o=%u of_signed_disagrees=%u value_errors=%u flag_errors=%u source_errors=%u elapsed_ns=%llu wait_ns=%llu context_errors=%u timeout=%u\n",
              context, order, width, mode, trial, cpu, pc, obs.cpu, obs.pc, obs.hard,
              obs.irq_disabled, obs.pf_disabled, obs.cpu_after, obs.pc_after, obs.hard_after, obs.irq_after,
              obs.pf_after, initial_x, initial_o, source_x, source_o, obs.source_x_after, obs.source_o_after,
              obs.output_x, obs.output_o, initial_arithmetic, obs.armed_arithmetic, obs.middle_arithmetic,
              obs.returned_arithmetic, expected_x, expected_o, expected_middle, expected_arithmetic,
              cf, of, cx, co, signed_overflow, co != signed_overflow, value_errors, flag_errors, source_errors,
              obs.elapsed_ns, wait_ns, errors, timeout);
      if (failures) goto finish;
     }
finish:
 pr_info("PX3_ADX_RESULT cases=%u interrupts=%u of_signed_differences=%u preserved_zf_nonzero=%u failures=%u\n",
         cases, interrupts, of_signed_differences, preserved_zf_nonzero, failures);
 complete(&done);
 while (!kthread_should_stop()) schedule_timeout_interruptible(HZ);
 return 0;
}

static int __init start(void)
{
 if (!boot_cpu_has(X86_FEATURE_LAHF_LM) || !boot_cpu_has(X86_FEATURE_ADX)) return -EOPNOTSUPP;
 hrtimer_setup(&timer, tick, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 worker_task = kthread_create(worker, NULL, "px3-adx-flags");
 if (IS_ERR(worker_task)) return PTR_ERR(worker_task);
 kthread_bind(worker_task, 1);
 wake_up_process(worker_task); wait_for_completion(&done); kthread_stop(worker_task);
 return failures ? -EINVAL : 0;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: independent ADCX/ADOX flags and instruction order");
