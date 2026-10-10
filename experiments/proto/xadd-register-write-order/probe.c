// SPDX-License-Identifier: GPL-2.0
/* Native XADD versus copying the old destination after ADD. */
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
static unsigned int value_differences, same_register_sum_wins;
static u64 input_d, input_s;
static unsigned long initial_arithmetic;
struct observation {
 u64 d[2], s[2], elapsed[2];
 unsigned long armed[2], returned[2];
 unsigned int cpu, pc, hard, irq_disabled, pf_disabled;
 unsigned int cpu_after, pc_after, hard_after, irq_after, pf_after;
};
static struct observation obs;

static void operate(void)
{
 unsigned int kind;
 obs.cpu = raw_smp_processor_id(); obs.pc = preempt_count(); obs.hard = in_hardirq();
 obs.irq_disabled = irqs_disabled(); obs.pf_disabled = pagefault_disabled();
 for (kind = 0; kind < 2; ++kind) {
  u64 d = input_d, s = input_s, begin;
  unsigned long seed = ((initial_arithmetic & 0xff) << 8) | !!(initial_arithmetic & 0x800);
  unsigned long armed, returned;
  begin = ktime_get_ns();
  /* RBX is a normal asm operand, bound after the clock call. Legacy BL/BH
   * encodings avoid a REX prefix. RAX seeds flags, then holds the saved value
   * in the expansion; copying a register does not change arithmetic flags. */
#define EXECUTE(instruction) \
  asm volatile("addb $127, %%al\n\tsahf\n\tpushfq\n\tpopq %[armed]\n\t" \
               instruction "\n\tpushfq\n\tpopq %[returned]" \
               : [dest] "+&b"(d), [source] "+&r"(s), "+a"(seed), \
                 [armed] "=&r"(armed), [returned] "=&r"(returned) : : "memory", "cc")
#define SELECT(suffix, dr, sr, ar) \
  do { \
   if (kind) EXECUTE("mov" suffix " " dr ", " ar "\n\tadd" suffix " " sr ", " dr "\n\tmov" suffix " " ar ", " sr); \
   else EXECUTE("xadd" suffix " " sr ", " dr); \
  } while (0)
  if (form == 2) SELECT("b", "%%bl", "%%bh", "%%al");
  else if (form == 3) SELECT("b", "%%bh", "%%bl", "%%al");
  else if (form == 1) {
   switch (width) {
   case 8: SELECT("b", "%b[dest]", "%b[dest]", "%%al"); break;
   case 16: SELECT("w", "%w[dest]", "%w[dest]", "%%ax"); break;
   case 32: SELECT("l", "%k[dest]", "%k[dest]", "%%eax"); break;
   default: SELECT("q", "%[dest]", "%[dest]", "%%rax"); break;
   }
  } else {
   switch (width) {
   case 8: SELECT("b", "%b[dest]", "%b[source]", "%%al"); break;
   case 16: SELECT("w", "%w[dest]", "%w[source]", "%%ax"); break;
   case 32: SELECT("l", "%k[dest]", "%k[source]", "%%eax"); break;
   default: SELECT("q", "%[dest]", "%[source]", "%%rax"); break;
   }
  }
#undef SELECT
#undef EXECUTE
  obs.d[kind] = d; obs.s[kind] = s;
  obs.armed[kind] = armed & ARITHMETIC; obs.returned[kind] = returned & ARITHMETIC;
  obs.elapsed[kind] = ktime_get_ns() - begin;
 }
 obs.cpu_after = raw_smp_processor_id(); obs.pc_after = preempt_count();
 obs.hard_after = in_hardirq(); obs.irq_after = irqs_disabled(); obs.pf_after = pagefault_disabled();
}

static unsigned long addition_flags(u64 a, u64 b, u64 mask, u64 sign)
{
 u64 result = (a + b) & mask;
 unsigned int bit, parity = 0;
 for (bit = 0; bit < 8; ++bit) parity ^= !!(result & (1ULL << bit));
 return (result < a) | (!parity << 2) | (!!((a ^ b ^ result) & 16) << 4) |
        (!result << 6) | (!!(result & sign) << 7) | (!!(~(a ^ b) & (a ^ result) & sign) << 11);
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
 pr_info("PX3_XADD_SETUP online_cpus=%u forms=4 widths=4 modes=10 trials=2 controls=2 sahf_supported=%u\n",
         num_online_cpus(), boot_cpu_has(X86_FEATURE_LAHF_LM));
 for (context = 0; context < 2; ++context)
  for (width_slot = 0; width_slot < 4; ++width_slot)
   for (form = 0; form < 4; ++form)
    for (mode = 0; mode < 10; ++mode)
     for (trial = 0; trial < 2; ++trial) {
      unsigned int original_pc, original_irq, original_pf;
      unsigned int cpu, pc, timeout = 0, errors, value_errors, flag_errors, differs;
      unsigned long expected_flags;
      u64 begin, wait_ns = 0, mask, sign, d, s, old_destination, old_source, sum;
      u64 expected_d, expected_s, expanded_expected_d;
      width = 8U << width_slot;
      if (form >= 2 && width != 8) continue;
      original_pc = preempt_count(); original_irq = irqs_disabled(); original_pf = pagefault_disabled();
      sign = 1ULL << (width - 1); mask = width == 64 ? ~0ULL : (1ULL << width) - 1;
      switch (mode) {
      case 0: d = 0; s = 0; break;
      case 1: d = 0; s = 1; break;
      case 2: d = 1; s = 0; break;
      case 3: d = 15; s = 1; break;
      case 4: d = sign - 1; s = 1; break;
      case 5: d = sign; s = sign; break;
      case 6: d = mask; s = 1; break;
      case 7: d = mask; s = mask; break;
      case 8: d = 0x55; s = 0xaa; break;
      default: d = 0xaa; s = 0x55; break;
      }
      input_d = d | (0xdecafbad12340000ULL & ~mask);
      input_s = s | (0x1122334455660000ULL & ~mask);
      if (form >= 2) input_d = 0xdecafbad12340000ULL | (s << 8) | d;
      old_destination = form == 3 ? s : d;
      old_source = form == 1 ? d : form == 3 ? d : s;
      sum = (old_destination + old_source) & mask;
      expected_flags = addition_flags(old_destination, old_source, mask, sign);
      expected_s = input_s;
      if (form == 2) expected_d = (input_d & ~0xffffULL) | (old_destination << 8) | sum;
      else if (form == 3) expected_d = (input_d & ~0xffffULL) | (sum << 8) | old_destination;
      else {
       expected_d = write_operand(input_d, sum, mask);
       if (!form) expected_s = write_operand(input_s, old_destination, mask);
      }
      expanded_expected_d = form == 1 ? write_operand(input_d, old_destination, mask) : expected_d;
      initial_arithmetic = trial ? 0x40 : 0x895;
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
      value_errors = obs.d[0] != expected_d || obs.d[1] != expanded_expected_d || obs.s[0] != expected_s || obs.s[1] != expected_s;
      flag_errors = obs.armed[0] != initial_arithmetic || obs.armed[1] != initial_arithmetic ||
                    obs.returned[0] != expected_flags || obs.returned[1] != expected_flags;
      failures += !!(timeout || errors || value_errors || flag_errors);
      differs = obs.d[0] != obs.d[1] || obs.s[0] != obs.s[1]; value_differences += differs;
      same_register_sum_wins += form == 1 && (obs.d[0] & mask) != old_destination;
      ++cases;
      pr_info("PX3_XADD_CASE context=%u width=%u form=%u mode=%u trial=%u task_cpu=%u task_pc=%u cpu=%u pc=%u hard=%u irq_disabled=%u pf_disabled=%u cpu_after=%u pc_after=%u hard_after=%u irq_after=%u pf_after=%u input_d=%llu input_s=%llu old_destination=%llu old_source=%llu sum=%llu initial_arithmetic=%lu\n",
              context, width, form, mode, trial, cpu, pc, obs.cpu, obs.pc, obs.hard,
              obs.irq_disabled, obs.pf_disabled, obs.cpu_after, obs.pc_after, obs.hard_after, obs.irq_after,
              obs.pf_after, input_d, input_s, old_destination, old_source, sum, initial_arithmetic);
      pr_info("PX3_XADD_STATE context=%u width=%u form=%u mode=%u trial=%u d0=%llu d1=%llu s0=%llu s1=%llu armed0=%lu armed1=%lu returned0=%lu returned1=%lu expected_d=%llu expanded_expected_d=%llu expected_s=%llu expected_flags=%lu\n",
              context, width, form, mode, trial, obs.d[0], obs.d[1], obs.s[0], obs.s[1], obs.armed[0], obs.armed[1],
              obs.returned[0], obs.returned[1], expected_d, expanded_expected_d, expected_s, expected_flags);
      pr_info("PX3_XADD_TAIL context=%u width=%u form=%u mode=%u trial=%u value_difference=%u value_errors=%u flag_errors=%u elapsed0=%llu elapsed1=%llu wait_ns=%llu context_errors=%u timeout=%u\n",
              context, width, form, mode, trial, differs, value_errors, flag_errors, obs.elapsed[0], obs.elapsed[1], wait_ns, errors, timeout);
     }
 pr_info("PX3_XADD_RESULT cases=%u interrupts=%u value_differences=%u same_register_sum_wins=%u failures=%u\n",
         cases, interrupts, value_differences, same_register_sum_wins, failures);
 complete(&done);
 while (!kthread_should_stop()) schedule_timeout_interruptible(HZ);
 return 0;
}

static int __init start(void)
{
 if (!boot_cpu_has(X86_FEATURE_LAHF_LM)) return -EOPNOTSUPP;
 hrtimer_setup(&timer, tick, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 worker_task = kthread_create(worker, NULL, "px3-xadd");
 if (IS_ERR(worker_task)) return PTR_ERR(worker_task);
 kthread_bind(worker_task, 1);
 wake_up_process(worker_task); wait_for_completion(&done); kthread_stop(worker_task);
 return failures ? -EINVAL : 0;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: XADD aliases and write ordering versus MOV/ADD/MOV");
