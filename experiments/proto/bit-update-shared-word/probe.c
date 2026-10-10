// SPDX-License-Identifier: GPL-2.0
/* Four native bit updates: old-bit carry and memory must share one order. */
#include <linux/module.h>
#include <linux/kthread.h>
#include <linux/wait.h>
#include <linux/ktime.h>
#include <linux/uaccess.h>
#include <linux/smp.h>

#define TRIALS 128
#define GUARD 0xa5a5a5a5a5a5a5a5ULL
#define BASE 0xa5a5a5a500000000ULL
static struct { u64 left[8], value, right[7]; } cell __aligned(64);
static struct task_struct *threads[4];
static DECLARE_WAIT_QUEUE_HEAD(startq);
static DECLARE_WAIT_QUEUE_HEAD(doneq);
static atomic_t arrived = ATOMIC_INIT(0);
static unsigned int generation, mode, opcode, domain;
static bool exiting;
struct observation {
 u64 bit, elapsed_ns;
 unsigned int cf, cpu, pc, context_errors, timeout, completed;
};
static struct observation obs[4];
static bool completed(unsigned int seq)
{
 unsigned int id;
 for (id = 0; id < 4; ++id)
  if (smp_load_acquire(&obs[id].completed) != seq) return false;
 return true;
}
static u64 update(u64 value, u64 bit)
{
 if (opcode == 0) return value | (1ULL << bit);
 if (opcode == 1) return value & ~(1ULL << bit);
 return value ^ (1ULL << bit);
}
#define EXECUTE(prefix, instruction) \
 asm volatile(prefix instruction "q %[bit], %[mem]\n\tsetc %[cf]" \
  : [mem] "+m"(cell.value), [cf] "=qm"(cf) : [bit] "r"(bit) : "memory", "cc")
static int worker(void *argument)
{
 unsigned int id = (unsigned long)argument, seen = 0;
 for (;;) {
  unsigned int seq, cpu, pc, irq, pf, hard, timeout, errors;
  u64 bit, begin, elapsed;
  u8 cf;
  wait_event(startq, READ_ONCE(exiting) || kthread_should_stop() || smp_load_acquire(&generation) != seen);
  if (READ_ONCE(exiting) || kthread_should_stop()) return 0;
  seq = smp_load_acquire(&generation); bit = domain ? id : 0;
  preempt_disable();
  cpu = raw_smp_processor_id(); pc = preempt_count(); irq = irqs_disabled();
  pf = pagefault_disabled(); hard = in_hardirq();
  begin = ktime_get_ns(); atomic_inc(&arrived);
  while (atomic_read(&arrived) != 4 && ktime_get_ns() - begin < 1000000000ULL) cpu_relax();
  timeout = atomic_read(&arrived) != 4;
  begin = ktime_get_ns();
  if (opcode == 0) { if (mode) { EXECUTE("lock ", "bts"); } else { EXECUTE("", "bts"); } }
  else if (opcode == 1) { if (mode) { EXECUTE("lock ", "btr"); } else { EXECUTE("", "btr"); } }
  else { if (mode) { EXECUTE("lock ", "btc"); } else { EXECUTE("", "btc"); } }
  elapsed = ktime_get_ns() - begin;
  errors = cpu != id || cpu != raw_smp_processor_id() || pc != preempt_count() ||
           irq != irqs_disabled() || pf != pagefault_disabled() || hard != in_hardirq() || pc != 1 || irq || pf || hard;
  preempt_enable(); errors += preempt_count() != 0;
  obs[id].cf = cf; obs[id].bit = bit; obs[id].elapsed_ns = elapsed;
  obs[id].cpu = cpu; obs[id].pc = pc; obs[id].context_errors = errors; obs[id].timeout = timeout;
  seen = seq; smp_store_release(&obs[id].completed, seq); wake_up(&doneq);
 }
}
static int __init start(void)
{
 unsigned int id, trial, cases = 0, failures = 0, nonserial = 0, mismatches = 0, hidden_cases = 0;
 unsigned int i, j, k, l, step, orders, guards, errors, timeouts, memory_match, hidden;
 u64 initial, final, expected, state, begin, wait_ns, touched;
 int error = 0;
 pr_info("PX3_BITMEM_SETUP online_cpus=%u workers=4 forms=2 opcodes=3 domains=2 width=8 trials=%u aligned=%u\n",
         num_online_cpus(), TRIALS, IS_ALIGNED((unsigned long)&cell.value, 8));
 if (num_online_cpus() != 4) return -EINVAL;
 for (i = 0; i < ARRAY_SIZE(cell.left); ++i) cell.left[i] = GUARD;
 for (i = 0; i < ARRAY_SIZE(cell.right); ++i) cell.right[i] = GUARD;
 for (id = 0; id < 4; ++id) {
  threads[id] = kthread_create(worker, (void *)(unsigned long)id, "px3-bitm/%u", id);
  if (IS_ERR(threads[id])) { error = PTR_ERR(threads[id]); threads[id] = NULL; goto stop; }
  kthread_bind(threads[id], id); wake_up_process(threads[id]);
 }
 for (mode = 0; mode < 2; ++mode)
  for (opcode = 0; opcode < 3; ++opcode)
   for (domain = 0; domain < 2; ++domain)
    for (trial = 0; trial < TRIALS; ++trial) {
     touched = domain ? 15 : 1;
     initial = BASE | (opcode == 1 ? touched : 0); cell.value = initial;
     expected = initial;
     for (id = 0; id < 4; ++id) expected = update(expected, domain ? id : 0);
     atomic_set(&arrived, 0); begin = ktime_get_ns();
     smp_store_release(&generation, generation + 1); wake_up_all(&startq);
     if (!wait_event_timeout(doneq, completed(generation), 10 * HZ)) {
      pr_info("PX3_BITMEM_TIMEOUT mode=%u opcode=%u domain=%u trial=%u generation=%u\n", mode, opcode, domain, trial, generation);
      error = -ETIMEDOUT; goto stop;
     }
     wait_ns = ktime_get_ns() - begin; final = READ_ONCE(cell.value); orders = 0;
     /* Enumerate all 24 orders, comparing every returned old bit and memory. */
     for (i = 0; i < 4; ++i) for (j = 0; j < 4; ++j)
      for (k = 0; k < 4; ++k) for (l = 0; l < 4; ++l) {
       unsigned int order[4] = { i, j, k, l };
       if (i == j || i == k || i == l || j == k || j == l || k == l) continue;
       state = initial;
       for (step = 0; step < 4; ++step) {
        id = order[step];
        if (obs[id].cf != ((state >> obs[id].bit) & 1)) break;
        state = update(state, obs[id].bit);
       }
       orders += step == 4 && state == final;
      }
     memory_match = final == expected; hidden = memory_match && !orders;
     errors = timeouts = guards = 0;
     for (id = 0; id < 4; ++id) {
      errors += obs[id].context_errors; timeouts += obs[id].timeout;
      errors += obs[id].bit != (domain ? id : 0) || obs[id].cf > 1;
     }
     for (i = 0; i < ARRAY_SIZE(cell.left); ++i) guards += cell.left[i] != GUARD;
     for (i = 0; i < ARRAY_SIZE(cell.right); ++i) guards += cell.right[i] != GUARD;
     errors += (final & ~touched) != (initial & ~touched);
     errors += mode && !orders;
     failures += !!(errors || timeouts || guards); nonserial += !orders;
     mismatches += !memory_match; hidden_cases += hidden; ++cases;
     pr_info("PX3_BITMEM_CASE mode=%u opcode=%u domain=%u trial=%u initial=%llu final=%llu expected_final=%llu serial_orders=%u memory_match=%u carry_hidden=%u\n",
             mode, opcode, domain, trial, initial, final, expected, orders, memory_match, hidden);
     pr_info("PX3_BITMEM_STATE mode=%u opcode=%u domain=%u trial=%u cf0=%u cf1=%u cf2=%u cf3=%u bit0=%llu bit1=%llu bit2=%llu bit3=%llu elapsed0=%llu elapsed1=%llu elapsed2=%llu elapsed3=%llu\n",
             mode, opcode, domain, trial, obs[0].cf, obs[1].cf, obs[2].cf, obs[3].cf,
             obs[0].bit, obs[1].bit, obs[2].bit, obs[3].bit,
             obs[0].elapsed_ns, obs[1].elapsed_ns, obs[2].elapsed_ns, obs[3].elapsed_ns);
     pr_info("PX3_BITMEM_TAIL mode=%u opcode=%u domain=%u trial=%u cpu0=%u cpu1=%u cpu2=%u cpu3=%u pc0=%u pc1=%u pc2=%u pc3=%u arrived=%d wait_ns=%llu context_errors=%u worker_timeouts=%u guard_errors=%u failures=%u\n",
             mode, opcode, domain, trial, obs[0].cpu, obs[1].cpu, obs[2].cpu, obs[3].cpu,
             obs[0].pc, obs[1].pc, obs[2].pc, obs[3].pc, atomic_read(&arrived), wait_ns, errors, timeouts, guards, failures);
    }
stop:
 WRITE_ONCE(exiting, true); wake_up_all(&startq);
 for (id = 0; id < 4; ++id) if (threads[id]) kthread_stop(threads[id]);
 pr_info("PX3_BITMEM_RESULT cases=%u operations=%u nonserial_cases=%u memory_mismatches=%u hidden_cases=%u failures=%u\n",
         cases, cases * 4, nonserial, mismatches, hidden_cases, failures);
 return error; /* Recorded failures remain visible; init status is not verdict. */
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: shared-word BTS/BTR/BTC carry and atomicity");
