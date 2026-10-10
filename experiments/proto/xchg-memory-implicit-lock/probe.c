// SPDX-License-Identifier: GPL-2.0
/* Four-CPU native exchanges: old values must form one serial chain. */
#include <linux/module.h>
#include <linux/kthread.h>
#include <linux/wait.h>
#include <linux/ktime.h>
#include <linux/uaccess.h>
#include <linux/smp.h>

#define TRIALS 128
#define GUARD 0xa5a5a5a5a5a5a5a5ULL
#define TOKEN 0xdecafbad00000000ULL
static struct { u64 left[8], value, right[7]; } cell __aligned(64);
static struct task_struct *threads[4];
static DECLARE_WAIT_QUEUE_HEAD(startq);
static DECLARE_WAIT_QUEUE_HEAD(doneq);
static atomic_t arrived = ATOMIC_INIT(0), loaded = ATOMIC_INIT(0);
static unsigned int generation, mode, width;
static bool exiting;
struct observation {
 u64 old, incoming, elapsed_ns;
 unsigned int cpu, pc, irq, pf, hard, context_errors, timeout, completed;
};
static struct observation obs[4];

static bool completed(unsigned int seq)
{
 unsigned int id;
 for (id = 0; id < 4; ++id)
  if (smp_load_acquire(&obs[id].completed) != seq) return false;
 return true;
}
static unsigned int rendezvous(atomic_t *counter)
{
 u64 start = ktime_get_ns();
 atomic_inc(counter);
 while (atomic_read(counter) != 4 && ktime_get_ns() - start < 1000000000ULL) cpu_relax();
 return atomic_read(counter) != 4;
}
static int worker(void *argument)
{
 unsigned int id = (unsigned long)argument, seen = 0;
 for (;;) {
  unsigned int seq, cpu, pc, irq, pf, hard, timeout, errors;
  u64 incoming, old, begin, elapsed;
  wait_event(startq, READ_ONCE(exiting) || kthread_should_stop() || smp_load_acquire(&generation) != seen);
  if (READ_ONCE(exiting) || kthread_should_stop()) return 0;
  seq = smp_load_acquire(&generation);
  incoming = TOKEN | (id + 1); old = incoming;
  preempt_disable();
  cpu = raw_smp_processor_id(); pc = preempt_count(); irq = irqs_disabled();
  pf = pagefault_disabled(); hard = in_hardirq();
  timeout = rendezvous(&arrived);
  begin = ktime_get_ns();
  if (mode < 2) {
   if (width == 4) {
    if (mode) asm volatile("lock xchgl %k[old], %[mem]" : [old] "+r"(old), [mem] "+m"(*(u32 *)&cell.value) : : "memory");
    else asm volatile("xchgl %k[old], %[mem]" : [old] "+r"(old), [mem] "+m"(*(u32 *)&cell.value) : : "memory");
   } else {
    if (mode) asm volatile("lock xchgq %[old], %[mem]" : [old] "+r"(old), [mem] "+m"(cell.value) : : "memory");
    else asm volatile("xchgq %[old], %[mem]" : [old] "+r"(old), [mem] "+m"(cell.value) : : "memory");
   }
  } else {
   /* Force a legal overlap in the proposed split exchange: all four MOV
    * reads finish before any MOV write. Explicit fences and the rendezvous
    * order accesses, but do not make the read/write pair indivisible. */
   if (width == 4) asm volatile("movl %[mem], %k[old]\n\tmfence" : [old] "=r"(old) : [mem] "m"(*(u32 *)&cell.value) : "memory");
   else asm volatile("movq %[mem], %[old]\n\tmfence" : [old] "=r"(old) : [mem] "m"(cell.value) : "memory");
   timeout += rendezvous(&loaded);
   if (width == 4) asm volatile("mfence\n\tmovl %k[incoming], %[mem]" : [mem] "=m"(*(u32 *)&cell.value) : [incoming] "r"(incoming) : "memory");
   else asm volatile("mfence\n\tmovq %[incoming], %[mem]" : [mem] "=m"(cell.value) : [incoming] "r"(incoming) : "memory");
  }
  elapsed = ktime_get_ns() - begin;
  errors = cpu != id || cpu != raw_smp_processor_id() || pc != preempt_count() ||
           irq != irqs_disabled() || pf != pagefault_disabled() || hard != in_hardirq() || pc != 1 || irq || pf || hard;
  preempt_enable(); errors += preempt_count() != 0;
  obs[id].old = old; obs[id].incoming = incoming; obs[id].elapsed_ns = elapsed;
  obs[id].cpu = cpu; obs[id].pc = pc; obs[id].irq = irq; obs[id].pf = pf;
  obs[id].hard = hard; obs[id].context_errors = errors; obs[id].timeout = timeout;
  seen = seq;
  smp_store_release(&obs[id].completed, seq); wake_up(&doneq);
 }
}

static int __init start(void)
{
 unsigned int id, trial, slot, cases = 0, failures = 0, atomic_cases = 0, split_cases = 0;
 unsigned int zero_returns = 0, guards, errors, timeouts, steps, serializable, order, distinct, i, j, used;
 u64 initial, final, mask, chain_value, begin, wait_ns;
 int error = 0;
 pr_info("PX3_XCHGMEM_SETUP online_cpus=%u workers=4 forms=3 widths=2 trials=%u aligned=%u\n",
         num_online_cpus(), TRIALS, IS_ALIGNED((unsigned long)&cell.value, 8));
 if (num_online_cpus() != 4) return -EINVAL;
 for (i = 0; i < ARRAY_SIZE(cell.left); ++i) cell.left[i] = GUARD;
 for (i = 0; i < ARRAY_SIZE(cell.right); ++i) cell.right[i] = GUARD;
 for (id = 0; id < 4; ++id) {
  threads[id] = kthread_create(worker, (void *)(unsigned long)id, "px3-xchgm/%u", id);
  if (IS_ERR(threads[id])) { error = PTR_ERR(threads[id]); threads[id] = NULL; goto stop; }
  kthread_bind(threads[id], id); wake_up_process(threads[id]);
 }
 for (mode = 0; mode < 3; ++mode)
  for (slot = 0; slot < 2; ++slot)
   for (trial = 0; trial < TRIALS; ++trial) {
    unsigned int zeros = 0;
    width = slot ? 8 : 4; mask = slot ? ~0ULL : 0xffffffffULL;
    initial = slot ? 0 : 0xa5a5a5a500000000ULL; cell.value = initial;
    atomic_set(&arrived, 0); atomic_set(&loaded, 0);
    begin = ktime_get_ns();
    smp_store_release(&generation, generation + 1); wake_up_all(&startq);
    if (!wait_event_timeout(doneq, completed(generation), 10 * HZ)) {
     pr_info("PX3_XCHGMEM_TIMEOUT mode=%u width=%u trial=%u generation=%u\n", mode, width, trial, generation);
     error = -ETIMEDOUT; goto stop;
    }
    wait_ns = ktime_get_ns() - begin; final = READ_ONCE(cell.value);
    chain_value = initial & mask; used = 0; steps = 0; order = 0;
    for (i = 0; i < 4; ++i) {
     for (j = 0; j < 4; ++j)
      if (!(used & (1U << j)) && obs[j].old == chain_value) break;
     if (j == 4) break;
     used |= 1U << j; order |= (j + 1) << (4 * steps++); chain_value = obs[j].incoming & mask;
    }
    serializable = steps == 4 && final == ((initial & ~mask) | chain_value);
    errors = timeouts = guards = distinct = 0;
    for (i = 0; i < 4; ++i) {
     bool unique = true;
     for (j = 0; j < i; ++j) if (obs[i].old == obs[j].old) unique = false;
     distinct += unique; zeros += obs[i].old == 0;
     errors += obs[i].context_errors; timeouts += obs[i].timeout;
     errors += obs[i].incoming != (TOKEN | (i + 1));
     errors += width == 4 && obs[i].old >> 32 != 0;
     errors += mode == 2 && obs[i].old != 0;
    }
    for (i = 0; i < ARRAY_SIZE(cell.left); ++i) guards += cell.left[i] != GUARD;
    for (i = 0; i < ARRAY_SIZE(cell.right); ++i) guards += cell.right[i] != GUARD;
    errors += (final & ~mask) != (initial & ~mask);
    errors += (final & mask) < (TOKEN & mask) + 1 || (final & mask) > (TOKEN & mask) + 4;
    errors += serializable != (mode < 2) || zeros != (mode < 2 ? 1 : 4) || distinct != (mode < 2 ? 4 : 1);
    failures += !!(errors || timeouts || guards); zero_returns += zeros;
    atomic_cases += mode < 2; split_cases += mode == 2; ++cases;
    pr_info("PX3_XCHGMEM_CASE mode=%u width=%u trial=%u initial=%llu final=%llu serializable=%u chain_steps=%u order=%u distinct_reads=%u zero_reads=%u\n",
            mode, width, trial, initial, final, serializable, steps, order, distinct, zeros);
    pr_info("PX3_XCHGMEM_STATE mode=%u width=%u trial=%u old0=%llu old1=%llu old2=%llu old3=%llu incoming0=%llu incoming1=%llu incoming2=%llu incoming3=%llu elapsed0=%llu elapsed1=%llu elapsed2=%llu elapsed3=%llu cpu0=%u cpu1=%u cpu2=%u cpu3=%u pc0=%u pc1=%u pc2=%u pc3=%u\n",
            mode, width, trial, obs[0].old, obs[1].old, obs[2].old, obs[3].old,
            obs[0].incoming, obs[1].incoming, obs[2].incoming, obs[3].incoming,
            obs[0].elapsed_ns, obs[1].elapsed_ns, obs[2].elapsed_ns, obs[3].elapsed_ns,
            obs[0].cpu, obs[1].cpu, obs[2].cpu, obs[3].cpu, obs[0].pc, obs[1].pc, obs[2].pc, obs[3].pc);
    pr_info("PX3_XCHGMEM_TAIL mode=%u width=%u trial=%u arrived=%d loaded=%d wait_ns=%llu context_errors=%u worker_timeouts=%u guard_errors=%u failures=%u\n",
            mode, width, trial, atomic_read(&arrived), atomic_read(&loaded), wait_ns, errors, timeouts, guards, failures);
    if (failures) { error = -EINVAL; goto stop; }
   }
 pr_info("PX3_XCHGMEM_RESULT cases=%u atomic_cases=%u split_cases=%u operations=%u zero_returns=%u failures=%u\n",
         cases, atomic_cases, split_cases, cases * 4, zero_returns, failures);
stop:
 WRITE_ONCE(exiting, true); wake_up_all(&startq);
 for (id = 0; id < 4; ++id) if (threads[id]) kthread_stop(threads[id]);
 return error;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: memory XCHG implicit locking versus fenced split exchanges");
