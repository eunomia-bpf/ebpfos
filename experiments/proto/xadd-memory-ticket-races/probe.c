// SPDX-License-Identifier: GPL-2.0
/* Native XADD tickets: retain every returned value from four concurrent CPUs. */
#include <linux/module.h>
#include <linux/kthread.h>
#include <linux/wait.h>
#include <linux/ktime.h>
#include <linux/uaccess.h>
#include <linux/smp.h>
#include <linux/vmalloc.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>

#define TRIALS 16
#define ITERATIONS 1024
#define OPERATIONS (4 * ITERATIONS)
#define GUARD 0xa5a5a5a5a5a5a5a5ULL
static struct { u64 left[8], value, right[7]; } cell __aligned(64);
static struct task_struct *threads[4];
static DECLARE_WAIT_QUEUE_HEAD(startq);
static DECLARE_WAIT_QUEUE_HEAD(doneq);
static atomic_t arrived = ATOMIC_INIT(0);
static unsigned int generation, mode, width;
static bool exiting;
static u64 *tickets;
static size_t export_bytes;
struct observation {
 u64 elapsed_ns;
 unsigned int cpu, pc, context_errors, timeout, completed;
};
static struct observation obs[4];
static bool completed(unsigned int seq)
{
 unsigned int id;
 for (id = 0; id < 4; ++id)
  if (smp_load_acquire(&obs[id].completed) != seq) return false;
 return true;
}
static int worker(void *argument)
{
 unsigned int id = (unsigned long)argument, seen = 0;
 for (;;) {
  unsigned int seq, cpu, pc, irq, pf, hard, timeout, errors, iteration;
  u64 begin, elapsed, *returns;
  wait_event(startq, READ_ONCE(exiting) || kthread_should_stop() || smp_load_acquire(&generation) != seen);
  if (READ_ONCE(exiting) || kthread_should_stop()) return 0;
  seq = smp_load_acquire(&generation);
  returns = tickets + (seq - 1) * OPERATIONS + id * ITERATIONS;
  preempt_disable();
  cpu = raw_smp_processor_id(); pc = preempt_count(); irq = irqs_disabled();
  pf = pagefault_disabled(); hard = in_hardirq();
  begin = ktime_get_ns(); atomic_inc(&arrived);
  while (atomic_read(&arrived) != 4 && ktime_get_ns() - begin < 1000000000ULL) cpu_relax();
  timeout = atomic_read(&arrived) != 4;
  begin = ktime_get_ns();
  for (iteration = 0; iteration < ITERATIONS; ++iteration) {
   u64 addend = width == 4 ? 0xfeedface00000001ULL : 1;
   if (width == 4) {
    if (mode) asm volatile("lock xaddl %k[addend], %[mem]" : [addend] "+r"(addend), [mem] "+m"(*(u32 *)&cell.value) : : "memory", "cc");
    else asm volatile("xaddl %k[addend], %[mem]" : [addend] "+r"(addend), [mem] "+m"(*(u32 *)&cell.value) : : "memory", "cc");
   } else {
    if (mode) asm volatile("lock xaddq %[addend], %[mem]" : [addend] "+r"(addend), [mem] "+m"(cell.value) : : "memory", "cc");
    else asm volatile("xaddq %[addend], %[mem]" : [addend] "+r"(addend), [mem] "+m"(cell.value) : : "memory", "cc");
   }
   returns[iteration] = addend;
  }
  elapsed = ktime_get_ns() - begin;
  errors = cpu != id || cpu != raw_smp_processor_id() || pc != preempt_count() ||
           irq != irqs_disabled() || pf != pagefault_disabled() || hard != in_hardirq() || pc != 1 || irq || pf || hard;
  preempt_enable(); errors += preempt_count() != 0;
  obs[id].elapsed_ns = elapsed; obs[id].cpu = cpu; obs[id].pc = pc;
  obs[id].context_errors = errors; obs[id].timeout = timeout;
  seen = seq; smp_store_release(&obs[id].completed, seq); wake_up(&doneq);
 }
}
static ssize_t read_tickets(struct file *file, char __user *buffer, size_t size, loff_t *position)
{
 return simple_read_from_buffer(buffer, size, position, tickets, export_bytes);
}
static const struct file_operations operations = { .owner = THIS_MODULE, .read = read_tickets };
static struct miscdevice device = { .minor = MISC_DYNAMIC_MINOR, .name = "px3-xadd-tickets", .fops = &operations };
static int __init start(void)
{
 unsigned int id, trial, slot, cases = 0, failures = 0, loss_cases = 0, duplicate_cases = 0;
 unsigned int i, unique, duplicates, range_errors, high_errors, errors, timeouts, guards, lost;
 u64 initial, final, mask, begin, wait_ns, value, maximum, total_lost = 0, total_duplicates = 0;
 u8 *seen_tickets;
 int error = 0;
 pr_info("PX3_XADDMEM_SETUP online_cpus=%u workers=4 forms=2 widths=2 trials=%u iterations=%u operations_per_trial=%u aligned=%u\n",
         num_online_cpus(), TRIALS, ITERATIONS, OPERATIONS, IS_ALIGNED((unsigned long)&cell.value, 8));
 if (num_online_cpus() != 4) return -EINVAL;
 tickets = vcalloc(4 * TRIALS * OPERATIONS, sizeof(*tickets));
 seen_tickets = vzalloc(OPERATIONS);
 if (!tickets || !seen_tickets) { error = -ENOMEM; goto release; }
 for (i = 0; i < ARRAY_SIZE(cell.left); ++i) cell.left[i] = GUARD;
 for (i = 0; i < ARRAY_SIZE(cell.right); ++i) cell.right[i] = GUARD;
 for (id = 0; id < 4; ++id) {
  threads[id] = kthread_create(worker, (void *)(unsigned long)id, "px3-xaddm/%u", id);
  if (IS_ERR(threads[id])) { error = PTR_ERR(threads[id]); threads[id] = NULL; goto stop; }
  kthread_bind(threads[id], id); wake_up_process(threads[id]);
 }
 for (mode = 0; mode < 2; ++mode)
  for (slot = 0; slot < 2; ++slot)
   for (trial = 0; trial < TRIALS; ++trial) {
    width = slot ? 8 : 4; mask = slot ? ~0ULL : 0xffffffffULL;
    initial = slot ? 0 : 0xa5a5a5a500000000ULL; cell.value = initial;
    atomic_set(&arrived, 0); begin = ktime_get_ns();
    smp_store_release(&generation, generation + 1); wake_up_all(&startq);
    if (!wait_event_timeout(doneq, completed(generation), 10 * HZ)) {
     pr_info("PX3_XADDMEM_TIMEOUT mode=%u width=%u trial=%u generation=%u\n", mode, width, trial, generation);
     ++failures; goto stop;
    }
    wait_ns = ktime_get_ns() - begin; final = READ_ONCE(cell.value);
    memset(seen_tickets, 0, OPERATIONS); unique = duplicates = range_errors = high_errors = 0; maximum = 0;
    for (i = 0; i < OPERATIONS; ++i) {
     value = tickets[cases * OPERATIONS + i]; maximum = max(maximum, value);
     high_errors += width == 4 && value >> 32 != 0;
     if (value >= OPERATIONS) { ++range_errors; continue; }
     if (seen_tickets[value]) ++duplicates;
     else { seen_tickets[value] = 1; ++unique; }
    }
    errors = timeouts = guards = 0;
    for (i = 0; i < 4; ++i) { errors += obs[i].context_errors; timeouts += obs[i].timeout; }
    for (i = 0; i < ARRAY_SIZE(cell.left); ++i) guards += cell.left[i] != GUARD;
    for (i = 0; i < ARRAY_SIZE(cell.right); ++i) guards += cell.right[i] != GUARD;
    errors += (final & ~mask) != (initial & ~mask) || (final & mask) > OPERATIONS;
    errors += mode && ((final & mask) != OPERATIONS || unique != OPERATIONS || duplicates);
    failures += !!(errors || timeouts || guards || range_errors || high_errors);
    lost = (final & mask) <= OPERATIONS ? OPERATIONS - (final & mask) : 0;
    total_lost += lost; total_duplicates += duplicates;
    loss_cases += !!lost; duplicate_cases += !!duplicates; ++cases;
    export_bytes = cases * OPERATIONS * sizeof(*tickets);
    pr_info("PX3_XADDMEM_CASE mode=%u width=%u trial=%u case_index=%u initial=%llu final=%llu unique=%u duplicates=%u missing=%u lost=%u maximum=%llu range_errors=%u high_errors=%u\n",
            mode, width, trial, cases - 1, initial, final, unique, duplicates, OPERATIONS - unique, lost, maximum, range_errors, high_errors);
    pr_info("PX3_XADDMEM_STATE mode=%u width=%u trial=%u elapsed0=%llu elapsed1=%llu elapsed2=%llu elapsed3=%llu cpu0=%u cpu1=%u cpu2=%u cpu3=%u pc0=%u pc1=%u pc2=%u pc3=%u\n",
            mode, width, trial, obs[0].elapsed_ns, obs[1].elapsed_ns, obs[2].elapsed_ns, obs[3].elapsed_ns,
            obs[0].cpu, obs[1].cpu, obs[2].cpu, obs[3].cpu, obs[0].pc, obs[1].pc, obs[2].pc, obs[3].pc);
    pr_info("PX3_XADDMEM_TAIL mode=%u width=%u trial=%u arrived=%d wait_ns=%llu context_errors=%u worker_timeouts=%u guard_errors=%u failures=%u\n",
            mode, width, trial, atomic_read(&arrived), wait_ns, errors, timeouts, guards, failures);
   }
stop:
 WRITE_ONCE(exiting, true); wake_up_all(&startq);
 for (id = 0; id < 4; ++id) if (threads[id]) kthread_stop(threads[id]);
 pr_info("PX3_XADDMEM_RESULT cases=%u operations=%u loss_cases=%u duplicate_cases=%u lost=%llu duplicates=%llu export_bytes=%zu failures=%u\n",
         cases, cases * OPERATIONS, loss_cases, duplicate_cases, total_lost, total_duplicates, export_bytes, failures);
 /* Retain completed samples even if an expectation fails. The measured
  * failure count remains in the result; init success only enables export. */
 if (!error) error = misc_register(&device);
release:
 vfree(seen_tickets);
 if (error) { vfree(tickets); tickets = NULL; }
 return error;
}
static void __exit finish(void) { misc_deregister(&device); vfree(tickets); }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: concurrent XADD old-value tickets with and without LOCK");
