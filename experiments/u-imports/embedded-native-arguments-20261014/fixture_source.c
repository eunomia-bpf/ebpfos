/* SPDX-License-Identifier: GPL-2.0-only */
#include <linux/sched.h>
extern unsigned long test_lock(raw_spinlock_t *);
extern void test_unlock(raw_spinlock_t *, unsigned long);
unsigned long input;
__attribute__((__noinline__)) unsigned long embedded_read(struct task_struct *task, unsigned long n)
{
 unsigned long flags = test_lock(&task->pi_lock);
 unsigned int value = task->prio;
 test_unlock(&task->pi_lock, flags);
 return ((unsigned long)value) ^ n;
}
__attribute__((section("syscall"))) unsigned long fixture_run(void *ctx)
{
 struct task_struct *(*current_task)(void) = (void *)158;
 return embedded_read(current_task(), input);
}
const char _license[] __attribute__((section("license"))) = "GPL";
