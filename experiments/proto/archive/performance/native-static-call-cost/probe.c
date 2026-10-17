// SPDX-License-Identifier: GPL-2.0
#include <linux/module.h>
#include <linux/static_call.h>
#include <linux/kthread.h>
#include <linux/rcupdate.h>
#include <linux/ktime.h>
#include <linux/delay.h>
#include <asm/msr.h>

static atomic64_t calls[2], mixed;
static struct task_struct *workers[4];
static volatile u64 sink;
static noinline u64 old_tail(u64 x) { return (x & 0xffff) | (1ULL << 16); }
static noinline u64 new_tail(u64 x) { return (x & 0xffff) | (2ULL << 16); }
static noinline u64 old_call(u64 x) { return old_tail(x*1664525+1013904223) | (1ULL << 32); }
static noinline u64 new_call(u64 x) { return new_tail(x*1664525+1013904224) | (2ULL << 32); }
DEFINE_STATIC_CALL(px1_entry, old_call);

static void bench(void)
{
 unsigned int repeat, slot, mode, i;
 const unsigned int n = 4096;
 /* Short paired samples: mask local scheduling/IRQs only during a sample. */
 for (repeat = 0; repeat < 50; ++repeat) for (slot = 0; slot < 3; ++slot) {
  unsigned long flags;
  u64 start, elapsed, x = repeat+1;
  mode = (repeat+slot)%3;
  preempt_disable();
  local_irq_save(flags);
  start = rdtsc_ordered();
  if (mode == 0) for (i = 0; i < n; ++i) x = old_call(x);
  else if (mode == 1) for (i = 0; i < n; ++i) x = static_call(px1_entry)(x);
  else for (i = 0; i < n; ++i) {
   rcu_read_lock();
   x = static_call(px1_entry)(x);
   rcu_read_unlock();
  }
  elapsed = rdtsc_ordered()-start;
  local_irq_restore(flags);
  preempt_enable();
  sink = x;
  pr_info("PX1_CYCLES repeat=%u mode=%u calls=%u tsc_ticks=%llu\n", repeat, mode, n, elapsed);
  cond_resched();
 }
}
static int worker(void *unused)
{
 u64 x = 1;
 while (!kthread_should_stop()) {
  u64 out;
  rcu_read_lock();
  out = static_call(px1_entry)(x++);
  if ((out >> 32) != ((out >> 16) & 0xffff)) atomic64_inc(&mixed);
  atomic64_inc(&calls[(out >> 32)-1]);
  rcu_read_unlock();
  cond_resched();
 }
 return 0;
}
static int __init start(void)
{
 unsigned int i, j, count = min_t(unsigned int, 4, num_online_cpus());
 u64 late = 0;
 bench();
 for (i = 0; i < count; ++i) {
  workers[i] = kthread_run(worker, NULL, "px1-static/%u", i);
  if (IS_ERR(workers[i])) {
   int err = PTR_ERR(workers[i]);
   while (i) kthread_stop(workers[--i]);
   return err;
  }
 }
 msleep(20);
 for (j = 0; j < 16; ++j) {
  unsigned int retired = j%2;
  u64 before = ktime_get_ns(), patched, grace, old_count;
  static_call_update(px1_entry, retired ? old_call : new_call);
  patched = ktime_get_ns();
  synchronize_rcu();
  grace = ktime_get_ns();
  old_count = atomic64_read(&calls[retired]);
  msleep(2);
  late += atomic64_read(&calls[retired])-old_count;
  pr_info("PX1_PATCH index=%u patch_ns=%llu grace_ns=%llu\n", j, patched-before, grace-patched);
 }
 for (i = 0; i < count; ++i) kthread_stop(workers[i]);
 pr_info("PX1_RESULT workers=%u old_calls=%lld new_calls=%lld mixed=%lld late=%llu static_call_inline=%u\n",
  count, atomic64_read(&calls[0]), atomic64_read(&calls[1]), atomic64_read(&mixed), late,
  IS_ENABLED(CONFIG_HAVE_STATIC_CALL_INLINE));
 return atomic64_read(&mixed) || late ? -EINVAL : 0;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("PX1 native Linux static-call cost and retirement control");
