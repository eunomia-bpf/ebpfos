// SPDX-License-Identifier: GPL-2.0
/* Native Linux diagnostic, deliberately outside the compiler/product path. */
#include <linux/module.h>
#include <linux/kthread.h>
#include <linux/rcupdate.h>
#include <linux/ktime.h>
#include <linux/delay.h>

typedef u64 (*operation)(u64);
static atomic64_t calls[2], mixed;
static struct task_struct *workers[4];
static volatile u64 sink;
static noinline u64 old_tail(u64 x) { return (x & 0xffff) | (1ULL << 16); }
static noinline u64 new_tail(u64 x) { return (x & 0xffff) | (2ULL << 16); }
static noinline u64 old_call(u64 x)
{
 unsigned int i;
 for (i = 0; i < 32; ++i) x = x * 1664525 + 1013904223;
 return old_tail(x) | (1ULL << 32);
}
static noinline u64 new_call(u64 x)
{
 unsigned int i;
 for (i = 0; i < 32; ++i) x = x * 1664525 + 1013904223;
 return new_tail(x) | (2ULL << 32);
}
static operation __rcu entry = old_call;
static int worker(void *unused)
{
 u64 x = 1;
 while (!kthread_should_stop()) {
  operation fn;
  u64 out;
  rcu_read_lock();
  fn = rcu_dereference(entry);
  out = fn(x++);
  if ((out >> 32) != ((out >> 16) & 0xffff)) atomic64_inc(&mixed);
  atomic64_inc(&calls[(out >> 32) - 1]);
  rcu_read_unlock();
  cond_resched();
 }
 return 0;
}
static void bench(void)
{
 unsigned int mode, repeat, i;
 const unsigned int n = 1000000;
 for (repeat = 0; repeat < 5; ++repeat) for (mode = 0; mode < 3; ++mode) {
  u64 x = 1, start = ktime_get_ns(), elapsed;
  for (i = 0; i < n; ++i) {
   if (mode == 0) x = old_call(x);
   else if (mode == 1) x = READ_ONCE(entry)(x);
   else {
    rcu_read_lock();
    x = rcu_dereference(entry)(x);
    rcu_read_unlock();
   }
  }
  elapsed = ktime_get_ns() - start;
  sink = x;
  pr_info("PX1_BENCH repeat=%u mode=%u calls=%u elapsed_ns=%llu\n", repeat, mode, n, elapsed);
  cond_resched();
 }
}
static int __init start(void)
{
 unsigned int i, j, count = min_t(unsigned int, 4, num_online_cpus());
 u64 late = 0;
 bench();
 for (i = 0; i < count; ++i) {
  workers[i] = kthread_run(worker, NULL, "px1-rcu/%u", i);
  if (IS_ERR(workers[i])) {
   int err = PTR_ERR(workers[i]);
   while (i) kthread_stop(workers[--i]);
   return err;
  }
 }
 msleep(20);
 for (j = 0; j < 32; ++j) {
  u64 before, after, retired_count;
  unsigned int retired = j % 2;
  before = ktime_get_ns();
  rcu_assign_pointer(entry, retired ? old_call : new_call);
  after = ktime_get_ns();
  synchronize_rcu();
  pr_info("PX1_SWITCH index=%u publish_ns=%llu grace_ns=%llu\n", j, after-before, ktime_get_ns()-after);
  retired_count = atomic64_read(&calls[retired]);
  msleep(2);
  late += atomic64_read(&calls[retired]) - retired_count;
 }
 for (i = 0; i < count; ++i) kthread_stop(workers[i]);
 pr_info("PX1_RESULT workers=%u old_calls=%lld new_calls=%lld mixed=%lld late=%llu\n", count,
         atomic64_read(&calls[0]), atomic64_read(&calls[1]), atomic64_read(&mixed), late);
 return (atomic64_read(&mixed) || late) ? -EINVAL : 0;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
