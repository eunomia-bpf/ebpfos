// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: CPU pinning, task exclusion and IRQ exclusion differ. */
#include <linux/module.h>
#include <linux/kthread.h>
#include <linux/completion.h>
#include <linux/hrtimer.h>
#include <linux/percpu.h>
#include <linux/ktime.h>

#define ROUNDS 64
#define HOLD_NS (3ULL * NSEC_PER_MSEC)
#define WAIT_NS NSEC_PER_SEC
static DEFINE_PER_CPU(u64, cell);
static struct task_struct *reader_task, *writer_task;
static struct hrtimer timer;
static cpumask_t pair;
static DECLARE_COMPLETION(reader_start);
static DECLARE_COMPLETION(reader_done);
static DECLARE_COMPLETION(writer_start);
static DECLARE_COMPLETION(writer_done);
static unsigned int mode, round_id, stopping, writes;
struct observation {
 unsigned int cpu, end_cpu, same, allowed;
 unsigned int writes_inside, writes_final;
 unsigned int start_pc, start_irq, start_md;
 unsigned int inside_pc, inside_irq, inside_md;
 unsigned int post_pc, post_irq, post_md;
 unsigned int writer_cpu, writer_pc, writer_irq, writer_md, writer_hard;
 unsigned int reader_state, switches, state_changed, timeout;
 int affinity_error;
 u64 first, inside, final, hold_ns;
};
static struct observation result;

static void write_cell(void)
{
 u64 *p = this_cpu_ptr(&cell);
 result.writer_cpu = raw_smp_processor_id();
 result.writer_pc = preempt_count();
 result.writer_irq = irqs_disabled();
 result.writer_md = current->migration_disabled;
 result.writer_hard = in_hardirq() ? 1 : 0;
 result.reader_state = READ_ONCE(reader_task->__state);
 WRITE_ONCE(*p, 2000 + round_id);
 smp_store_release(&writes, 1);
}

static enum hrtimer_restart tick(struct hrtimer *unused)
{
 write_cell();
 return HRTIMER_NORESTART;
}

static void delay(void)
{
 u64 start = ktime_get_ns();
 while (ktime_get_ns() - start < HOLD_NS)
  cpu_relax();
}

static void await_timer(void)
{
 u64 start = ktime_get_ns();
 while (!smp_load_acquire(&writes)) {
  if (ktime_get_ns() - start > WAIT_NS) {
   result.timeout = 1;
   break;
  }
  cpu_relax();
 }
}

static int writer(void *unused)
{
 for (;;) {
  wait_for_completion(&writer_start);
  if (READ_ONCE(stopping))
   return 0;
  if (mode == 0) {
   u64 start = ktime_get_ns();
   /* Force a real blocked reader, rather than relying on wake-up ordering. */
   while (!(READ_ONCE(reader_task->__state) & TASK_UNINTERRUPTIBLE)) {
    if (ktime_get_ns() - start > WAIT_NS) {
     result.timeout = 1;
     break;
    }
    schedule_timeout_uninterruptible(1);
   }
  }
  preempt_disable();
  write_cell();
  preempt_enable();
  complete(&writer_done);
 }
}

static void read_cell(void)
{
 u64 *saved;
 u64 begin;
 unsigned long irq_flags = 0, switches;
 unsigned int ambient_pc, ambient_md;
 bool ambient_irq;
 result.affinity_error = set_cpus_allowed_ptr(current, cpumask_of(1));
 ambient_pc = preempt_count();
 ambient_md = current->migration_disabled;
 ambient_irq = irqs_disabled();
 switches = current->nvcsw;
 if (mode == 0 || mode == 2)
  migrate_disable();
 else
  preempt_disable();
 if (mode == 3)
  local_irq_save(irq_flags);
 if (mode == 0 || mode == 2)
  result.affinity_error |= set_cpus_allowed_ptr(current, &pair);
 saved = this_cpu_ptr(&cell);
 WRITE_ONCE(*saved, 1000 + round_id);
 result.cpu = raw_smp_processor_id();
 result.first = READ_ONCE(*saved);
 result.start_pc = preempt_count();
 result.start_irq = irqs_disabled();
 result.start_md = current->migration_disabled;
 result.allowed = cpumask_weight(&current->cpus_mask);
 begin = ktime_get_ns();
 if (mode == 0 || mode == 4) {
  complete(&writer_start);
  if (mode == 0) {
   if (!wait_for_completion_timeout(&writer_done, 2 * HZ))
    result.timeout = 1;
  } else {
   delay();
  }
 } else {
  hrtimer_start(&timer, ns_to_ktime(500000), HRTIMER_MODE_REL_PINNED_HARD);
  if (mode == 3)
   delay();
  else
   await_timer();
 }
 result.inside = READ_ONCE(*saved);
 result.writes_inside = smp_load_acquire(&writes);
 result.inside_pc = preempt_count();
 result.inside_irq = irqs_disabled();
 result.inside_md = current->migration_disabled;
 if (mode == 3) {
  local_irq_restore(irq_flags);
  await_timer();
 }
 /* This point remains guarded. IRQ restoration in mode 3 is deliberate. */
 result.post_pc = preempt_count();
 result.post_irq = irqs_disabled();
 result.post_md = current->migration_disabled;
 result.end_cpu = raw_smp_processor_id();
 result.same = saved == this_cpu_ptr(&cell);
 result.hold_ns = ktime_get_ns() - begin;
 if (mode == 0 || mode == 2)
  migrate_enable();
 else
  preempt_enable();
 if (mode == 4 && !wait_for_completion_timeout(&writer_done, 2 * HZ))
  result.timeout = 1;
 if (mode != 0 && mode != 4)
  hrtimer_cancel(&timer); /* Join the callback before publishing the record. */
 result.final = READ_ONCE(*saved);
 result.writes_final = smp_load_acquire(&writes);
 result.switches = current->nvcsw - switches;
 result.state_changed = preempt_count() != ambient_pc ||
                        irqs_disabled() != ambient_irq ||
                        current->migration_disabled != ambient_md;
}

static int reader(void *unused)
{
 for (;;) {
  wait_for_completion(&reader_start);
  if (READ_ONCE(stopping))
   return 0;
  read_cell();
  complete(&reader_done);
 }
}

static int __init start(void)
{
 unsigned int cases = 0, failures = 0;
 int error = 0;
 if (num_online_cpus() != 4)
  return -ENODEV;
 cpumask_clear(&pair);
 cpumask_set_cpu(1, &pair);
 cpumask_set_cpu(2, &pair);
 hrtimer_setup(&timer, tick, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 reader_task = kthread_create(reader, NULL, "px3-pcpu-reader");
 if (IS_ERR(reader_task))
  return PTR_ERR(reader_task);
 writer_task = kthread_create(writer, NULL, "px3-pcpu-writer");
 if (IS_ERR(writer_task)) {
  error = PTR_ERR(writer_task); writer_task = NULL; goto stop;
 }
 error = set_cpus_allowed_ptr(reader_task, cpumask_of(1));
 if (error)
  goto stop;
 kthread_bind(writer_task, 1);
 wake_up_process(reader_task);
 wake_up_process(writer_task);
 for (mode = 0; mode < 5; ++mode)
  for (round_id = 0; round_id < ROUNDS; ++round_id) {
   unsigned int pc = (mode == 0 || mode == 2) ? 0 : 1;
   unsigned int md = !pc;
   unsigned int delayed = mode == 3 || mode == 4;
   unsigned int bad;
   memset(&result, 0, sizeof(result));
   writes = 0;
   complete(&reader_start);
   wait_for_completion(&reader_done);
   bad = result.cpu != 1 || result.end_cpu != 1 || !result.same ||
         result.allowed != (md ? 2 : 1) ||
         result.first != 1000 + round_id ||
         result.inside != (delayed ? 1000 : 2000) + round_id ||
         result.final != 2000 + round_id ||
         result.writes_inside != !delayed || result.writes_final != 1 ||
         result.start_pc != pc || result.inside_pc != pc || result.post_pc != pc ||
         result.start_md != md || result.inside_md != md || result.post_md != md ||
         result.start_irq != (mode == 3) || result.inside_irq != (mode == 3) ||
         result.post_irq || result.writer_cpu != 1 ||
         result.writer_hard != (mode != 0 && mode != 4) ||
         result.writer_irq != result.writer_hard ||
         (mode == 0 && (!result.switches || !(result.reader_state & TASK_UNINTERRUPTIBLE))) ||
         result.state_changed || result.timeout || result.affinity_error;
   pr_info("PX3_PCPU_CASE mode=%u round=%u cpu=%u end_cpu=%u same=%u allowed=%u first=%llu inside=%llu final=%llu writes_inside=%u writes_final=%u start_pc=%u start_irq=%u start_md=%u inside_pc=%u inside_irq=%u inside_md=%u post_pc=%u post_irq=%u post_md=%u writer_cpu=%u writer_pc=%u writer_irq=%u writer_md=%u writer_hard=%u reader_state=%u switches=%u hold_ns=%llu state_changed=%u timeout=%u affinity_error=%d bad=%u\n",
           mode, round_id, result.cpu, result.end_cpu, result.same, result.allowed,
           result.first, result.inside, result.final, result.writes_inside,
           result.writes_final, result.start_pc, result.start_irq, result.start_md,
           result.inside_pc, result.inside_irq, result.inside_md, result.post_pc,
           result.post_irq, result.post_md, result.writer_cpu, result.writer_pc,
           result.writer_irq, result.writer_md, result.writer_hard,
           result.reader_state, result.switches, result.hold_ns,
           result.state_changed, result.timeout, result.affinity_error, bad);
   ++cases;
   failures += bad;
  }
stop:
 WRITE_ONCE(stopping, 1);
 complete(&reader_start);
 complete(&writer_start);
 kthread_stop(reader_task);
 if (writer_task)
  kthread_stop(writer_task);
 hrtimer_cancel(&timer);
 pr_info("PX3_PCPU_RESULT cases=%u task_writes=%u hard_timers=%u failures=%u error=%d\n",
         cases, cases * 2 / 5, cases * 3 / 5, failures, error);
 return error ? error : failures ? -EINVAL : 0;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: per-CPU pinning versus task and interrupt exclusion");
