// SPDX-License-Identifier: GPL-2.0
/* Native partial versus full flags save/restore with an overflow consumer. */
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
static unsigned int delivered, failures, interrupts, overflow_losses, consumer_differences, ah_changes;
static u64 input_rax;
static unsigned long initial_arithmetic;
struct observation {
 u64 output[2], saved[2], elapsed[2];
 unsigned long armed[2], returned[2];
 u8 overflow[2];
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
  unsigned long seed = ((initial_arithmetic & 0xff) << 8) | !!(initial_arithmetic & 0x800);
  unsigned long armed, returned;
  u64 saved, begin;
  u8 overflow;
  begin = ktime_get_ns();
  /* Restore the test accumulator after seeding flags; MOV does not alter
   * the seed. The full control restores only the flags it just captured,
   * including the original interrupt-enable state of this context. */
#define EXECUTE(instruction) \
  asm volatile("addb $127, %%al\n\tsahf\n\tmovq %[original], %%rax\n\tpushfq\n\tpopq %[armed]\n\t" \
               instruction "\n\tpushfq\n\tpopq %[returned]\n\tseto %[overflow]" \
               : "+&a"(seed), [armed] "=&r"(armed), [returned] "=&r"(returned), \
                 [saved] "=&r"(saved), [overflow] "=&q"(overflow) \
               : [original] "r"(input_rax) : "memory", "cc")
  if (kind) EXECUTE("pushfq\n\tpopq %[saved]\n\txorb %%al, %%al\n\tpushq %[saved]\n\tpopfq");
  else EXECUTE("lahf\n\tmovq %%rax, %[saved]\n\txorb %%al, %%al\n\tsahf");
#undef EXECUTE
  obs.output[kind] = seed; obs.saved[kind] = saved; obs.overflow[kind] = overflow;
  obs.armed[kind] = armed; obs.returned[kind] = returned;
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
 static const unsigned long flag_bits[] = {1, 4, 16, 64, 128, 2048};
 static const u64 accumulator_low[] = {0, 0x5501, 0xaa7f, 0xff80};
 unsigned int context, mode, flag_slot, cases = 0;
 pr_info("PX3_LAHF_SETUP online_cpus=%u forms=2 modes=4 flag_states=64 sahf_supported=%u\n",
         num_online_cpus(), boot_cpu_has(X86_FEATURE_LAHF_LM));
 for (context = 0; context < 2; ++context)
  for (mode = 0; mode < 4; ++mode)
   for (flag_slot = 0; flag_slot < 64; ++flag_slot) {
    unsigned int original_pc = preempt_count(), original_irq = irqs_disabled(), original_pf = pagefault_disabled();
    unsigned int cpu, pc, timeout = 0, errors, value_errors, flag_errors, consumer_errors, bit, kind;
    unsigned long expected_partial, canonical;
    u64 begin, wait_ns = 0, expected_saved, expected_output0, expected_output1;
    initial_arithmetic = 0;
    for (bit = 0; bit < 6; ++bit)
     if (flag_slot & (1U << bit)) initial_arithmetic |= flag_bits[bit];
    input_rax = 0xdecafbad12340000ULL | accumulator_low[mode];
    canonical = (initial_arithmetic & 0xd5) | 2;
    expected_saved = (input_rax & ~0xff00ULL) | (canonical << 8);
    expected_output0 = expected_saved & ~0xffULL;
    expected_output1 = input_rax & ~0xffULL;
    expected_partial = initial_arithmetic & ~2048UL;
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
    value_errors = obs.saved[0] != expected_saved || obs.saved[1] != obs.armed[1] ||
                   obs.output[0] != expected_output0 || obs.output[1] != expected_output1;
    flag_errors = (obs.returned[0] & ARITHMETIC) != expected_partial ||
                  (obs.returned[1] & ARITHMETIC) != initial_arithmetic;
    for (kind = 0; kind < 2; ++kind) {
     flag_errors += (obs.armed[kind] & ARITHMETIC) != initial_arithmetic;
     flag_errors += (obs.returned[kind] & ~ARITHMETIC) != (obs.armed[kind] & ~ARITHMETIC);
     flag_errors += !!(obs.armed[kind] & 512) == context;
    }
    consumer_errors = obs.overflow[0] != 0 || obs.overflow[1] != !!(initial_arithmetic & 2048);
    failures += !!(timeout || errors || value_errors || flag_errors || consumer_errors);
    overflow_losses += !!((obs.armed[0] ^ obs.returned[0]) & 2048);
    consumer_differences += obs.overflow[0] != obs.overflow[1];
    ah_changes += ((obs.output[0] ^ input_rax) & 0xff00ULL) != 0; ++cases;
    pr_info("PX3_LAHF_CASE context=%u mode=%u flag_slot=%u task_cpu=%u task_pc=%u cpu=%u pc=%u hard=%u irq_disabled=%u pf_disabled=%u cpu_after=%u pc_after=%u hard_after=%u irq_after=%u pf_after=%u input_rax=%llu initial_arithmetic=%lu canonical_ah=%lu expected_saved=%llu expected_output0=%llu expected_output1=%llu expected_partial=%lu\n",
            context, mode, flag_slot, cpu, pc, obs.cpu, obs.pc, obs.hard,
            obs.irq_disabled, obs.pf_disabled, obs.cpu_after, obs.pc_after, obs.hard_after, obs.irq_after,
            obs.pf_after, input_rax, initial_arithmetic, canonical, expected_saved, expected_output0,
            expected_output1, expected_partial);
    pr_info("PX3_LAHF_STATE context=%u mode=%u flag_slot=%u output0=%llu output1=%llu saved0=%llu saved1=%llu armed0=%lu armed1=%lu returned0=%lu returned1=%lu overflow0=%u overflow1=%u\n",
            context, mode, flag_slot, obs.output[0], obs.output[1], obs.saved[0], obs.saved[1],
            obs.armed[0], obs.armed[1], obs.returned[0], obs.returned[1], obs.overflow[0], obs.overflow[1]);
    pr_info("PX3_LAHF_TAIL context=%u mode=%u flag_slot=%u value_errors=%u flag_errors=%u consumer_errors=%u elapsed0=%llu elapsed1=%llu wait_ns=%llu context_errors=%u timeout=%u\n",
            context, mode, flag_slot, value_errors, flag_errors, consumer_errors, obs.elapsed[0], obs.elapsed[1], wait_ns, errors, timeout);
   }
 pr_info("PX3_LAHF_RESULT cases=%u interrupts=%u overflow_losses=%u consumer_differences=%u ah_changes=%u failures=%u\n",
         cases, interrupts, overflow_losses, consumer_differences, ah_changes, failures);
 complete(&done);
 while (!kthread_should_stop()) schedule_timeout_interruptible(HZ);
 return 0;
}

static int __init start(void)
{
 if (!boot_cpu_has(X86_FEATURE_LAHF_LM)) return -EOPNOTSUPP;
 hrtimer_setup(&timer, tick, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 worker_task = kthread_create(worker, NULL, "px3-lahf");
 if (IS_ERR(worker_task)) return PTR_ERR(worker_task);
 kthread_bind(worker_task, 1);
 wake_up_process(worker_task); wait_for_completion(&done); kthread_stop(worker_task);
 return failures ? -EINVAL : 0;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: partial/full flags round trips with SETO consumer");
