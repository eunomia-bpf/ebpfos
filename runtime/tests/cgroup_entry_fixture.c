// SPDX-License-Identifier: GPL-2.0-only
/* Source-built task-context versions for the cgroup entry-link controls. */
#include <linux/module.h>
#include <linux/delay.h>
#include <linux/atomic.h>
#include <asm/ptrace.h>
static int hold;
static atomic_t ready = ATOMIC_INIT(0);
module_param(hold, int, 0600);
#define BODY __attribute__((__noinline__,optnone)) __visible
BODY long cgroup_pid_v1(const struct pt_regs *regs)
{
 if (READ_ONCE(hold)) {
  atomic_set(&ready, 1);
  while (READ_ONCE(hold)) msleep(10);
  atomic_set(&ready, 0);
 }
 return 61001;
}
BODY long cgroup_ppid_v1(const struct pt_regs *regs) { return 61002; }
BODY long cgroup_pid_v2(const struct pt_regs *regs) { return 62001; }
BODY long cgroup_ppid_v2(const struct pt_regs *regs) { return 62002; }
BODY long cgroup_bad(void) { return 0; }
static int ready_get(char *buffer, const struct kernel_param *unused)
{ return scnprintf(buffer, PAGE_SIZE, "%d\n", atomic_read(&ready)); }
static const struct kernel_param_ops ready_ops = { .get = ready_get };
module_param_cb(ready, &ready_ops, NULL, 0400);
static int __init start(void) { return 0; }
static void __exit finish(void) {}
module_init(start);module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Cgroup BPF entry-link source controls");
