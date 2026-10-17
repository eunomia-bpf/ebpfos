// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: ordinary-rotate full-turn value and defined carry effects. */
#include <linux/module.h>
#include <linux/kthread.h>
#include <linux/completion.h>
#include <linux/hrtimer.h>
#include <linux/ktime.h>
#include <linux/uaccess.h>
#include <asm/cpufeature.h>

#define TRIALS 2
#define ARITHMETIC 0x8d5UL
static struct task_struct *worker_task;
static DECLARE_COMPLETION(done);
static struct hrtimer timer;
static unsigned int delivered, kind, width, count, failures, interrupts;
static unsigned int zero_steps, masked_zero, ring_zero, zero32, zero_upper_cleared;
static unsigned int zero_full_retained, zero_flags_retained, one_masked, one_step_multibit, zero_carry_changed;
static u64 initial;
static unsigned long initial_arithmetic;
struct observation {
 u64 output, elapsed_ns;
 unsigned long armed_arithmetic, returned_arithmetic;
 unsigned int cpu, pc, hard, irq_disabled, pf_disabled;
 unsigned int cpu_after, pc_after, hard_after, irq_after, pf_after;
};
static struct observation obs;
static void operate(void)
{
 u64 result = initial, begin;
 unsigned long seed = ((initial_arithmetic & 0xff) << 8) | !!(initial_arithmetic & 0x800);
 unsigned long armed, returned;
 obs.cpu = raw_smp_processor_id(); obs.pc = preempt_count(); obs.hard = in_hardirq();
 obs.irq_disabled = irqs_disabled(); obs.pf_disabled = pagefault_disabled();
 begin = ktime_get_ns();
 /* ADD seeds OF, SAHF seeds the other arithmetic flags including carry.
  * No instruction between captures and the rotate changes those flags. */
#define ROTATE(op, suffix, output_reg) \
 asm volatile("addb $127, %%al\n\tsahf\n\tpushfq\n\tpopq %[armed]\n\t" \
              op suffix " %%cl, " output_reg "\n\tpushfq\n\tpopq %[returned]" \
              : [output] "+&r"(result), [armed] "=&r"(armed), [returned] "=&r"(returned), "+a"(seed) \
              : "c"((unsigned long)count) : "memory", "cc")
 switch (width) {
 case 8:
  if (kind) ROTATE("ror", "b", "%b[output]"); else ROTATE("rol", "b", "%b[output]"); break;
 case 16:
  if (kind) ROTATE("ror", "w", "%w[output]"); else ROTATE("rol", "w", "%w[output]"); break;
 case 32:
  if (kind) ROTATE("ror", "l", "%k[output]"); else ROTATE("rol", "l", "%k[output]"); break;
 default:
  if (kind) ROTATE("ror", "q", "%[output]"); else ROTATE("rol", "q", "%[output]"); break;
 }
#undef ROTATE
 obs.elapsed_ns = ktime_get_ns() - begin; obs.output = result;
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
 unsigned int context, width_slot, count_slot, mode, trial, cases = 0;
 pr_info("PX3_TURN_SETUP online_cpus=%u forms=2 widths=4 counts=10 modes=3 trials=%u sahf_supported=%u\n",
         num_online_cpus(), TRIALS, boot_cpu_has(X86_FEATURE_LAHF_LM));
 for (context = 0; context < 2; ++context)
  for (kind = 0; kind < 2; ++kind)
   for (width_slot = 0; width_slot < 4; ++width_slot)
    for (count_slot = 0; count_slot < 10; ++count_slot)
     for (mode = 0; mode < 3; ++mode)
      for (trial = 0; trial < TRIALS; ++trial) {
       unsigned int original_pc = preempt_count(), original_irq = irqs_disabled(), original_pf = pagefault_disabled();
       unsigned int cpu, pc, timeout = 0, errors, masked, steps, carry, step, outgoing, overflow;
       unsigned int value_errors, flag_errors, upper_cleared, full_retained, all_flags_retained, carry_changed;
       unsigned long flag_mask, expected_arithmetic;
       u64 begin, wait_ns = 0, mask, low, expected_low, expected_output;
       width = 8U << width_slot;
       switch (count_slot) {
       case 0: count = 0; break; case 1: count = 1; break;
       case 2: count = width; break; case 3: count = width + 1; break;
       case 4: count = width + 2; break; case 5: count = 32; break;
       case 6: count = 33; break; case 7: count = 64; break;
       case 8: count = 65; break; default: count = 255; break;
       }
       masked = count & (width == 64 ? 63 : 31);
       steps = masked % width;
       mask = width == 64 ? ~0ULL : (1ULL << width) - 1;
       low = mode == 0 ? 0 : mode == 1 ? 1 : (1ULL << (width - 1)) | 3;
       initial = low | (0xdecafbad12340000ULL & ~mask);
       initial_arithmetic = trial & 1 ? 0x40 : 0x895;
       expected_low = low; carry = initial_arithmetic & 1;
       /* Ordinary rotation does not use input CF for the value. Even
        * zero movement sets CF from an edge bit if the masked count is
        * nonzero. OF is defined by masked count one, not reduced steps. */
       for (step = 0; step < steps; ++step) {
        if (!kind) {
         outgoing = !!(expected_low & (1ULL << (width - 1)));
         expected_low = ((expected_low << 1) | outgoing) & mask;
        } else {
         outgoing = expected_low & 1;
         expected_low = (expected_low >> 1) | ((u64)outgoing << (width - 1));
        }
       }
       if (masked) carry = kind ? !!(expected_low & (1ULL << (width - 1))) : expected_low & 1;
       overflow = kind ? !!(expected_low & (1ULL << (width - 1))) ^ !!(expected_low & (1ULL << (width - 2))) :
                         !!(expected_low & (1ULL << (width - 1))) ^ carry;
       flag_mask = 0xd5 | (masked <= 1 ? 0x800 : 0);
       expected_arithmetic = (initial_arithmetic & 0xd4) | carry;
       if (!masked) expected_arithmetic |= initial_arithmetic & 0x800;
       else if (masked == 1) expected_arithmetic |= overflow << 11;
       expected_output = width == 32 ? expected_low : (initial & ~mask) | expected_low;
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
       value_errors = width == 32 && !steps ? (obs.output != initial && obs.output != expected_output) : obs.output != expected_output;
       flag_errors = obs.armed_arithmetic != initial_arithmetic ||
                     ((obs.returned_arithmetic ^ expected_arithmetic) & flag_mask);
       upper_cleared = width == 32 && !(obs.output >> 32); full_retained = obs.output == initial;
       all_flags_retained = obs.returned_arithmetic == initial_arithmetic;
       carry_changed = !!((obs.returned_arithmetic ^ initial_arithmetic) & 1);
       failures += !!(timeout || errors || value_errors || flag_errors);
       if (!steps) {
        ++zero_steps; masked_zero += !masked; ring_zero += !!masked; zero32 += width == 32;
        zero_upper_cleared += upper_cleared; zero_full_retained += full_retained;
        zero_flags_retained += all_flags_retained; zero_carry_changed += carry_changed;
       }
       one_masked += masked == 1; one_step_multibit += steps == 1 && masked > 1; ++cases;
       pr_info("PX3_TURN_CASE context=%u kind=%u width=%u count_slot=%u count=%u masked=%u steps=%u mode=%u trial=%u task_cpu=%u task_pc=%u cpu=%u pc=%u hard=%u irq_disabled=%u pf_disabled=%u cpu_after=%u pc_after=%u hard_after=%u irq_after=%u pf_after=%u initial=%llu initial_arithmetic=%lu armed_arithmetic=%lu output=%llu returned_arithmetic=%lu expected_low=%llu expected_output=%llu expected_carry=%u carry_changed=%u flag_mask=%lu expected_arithmetic=%lu value_errors=%u flag_errors=%u upper_cleared=%u full_retained=%u all_flags_retained=%u elapsed_ns=%llu wait_ns=%llu context_errors=%u timeout=%u\n",
               context, kind, width, count_slot, count, masked, steps, mode, trial, cpu, pc, obs.cpu, obs.pc, obs.hard,
               obs.irq_disabled, obs.pf_disabled, obs.cpu_after, obs.pc_after, obs.hard_after, obs.irq_after,
               obs.pf_after, initial, initial_arithmetic, obs.armed_arithmetic, obs.output, obs.returned_arithmetic,
               expected_low, expected_output, carry, carry_changed, flag_mask, expected_arithmetic, value_errors, flag_errors,
               upper_cleared, full_retained, all_flags_retained, obs.elapsed_ns, wait_ns, errors, timeout);
       if (failures) goto finish;
      }
finish:
 pr_info("PX3_TURN_RESULT cases=%u interrupts=%u zero_steps=%u masked_zero=%u ring_zero=%u zero32=%u zero_upper_cleared=%u zero_full_retained=%u zero_flags_retained=%u one_masked=%u one_step_multibit=%u zero_carry_changed=%u failures=%u\n",
         cases, interrupts, zero_steps, masked_zero, ring_zero, zero32, zero_upper_cleared, zero_full_retained,
         zero_flags_retained, one_masked, one_step_multibit, zero_carry_changed, failures);
 complete(&done);
 while (!kthread_should_stop()) schedule_timeout_interruptible(HZ);
 return 0;
}
static int __init start(void)
{
 if (!boot_cpu_has(X86_FEATURE_LAHF_LM)) return -EOPNOTSUPP;
 hrtimer_setup(&timer, tick, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 worker_task = kthread_create(worker, NULL, "px3-rotate-turn");
 if (IS_ERR(worker_task)) return PTR_ERR(worker_task);
 kthread_bind(worker_task, 1);
 wake_up_process(worker_task); wait_for_completion(&done); kthread_stop(worker_task);
 return failures ? -EINVAL : 0;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: ordinary rotate full turns and carry/width effects");
