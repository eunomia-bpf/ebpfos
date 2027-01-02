/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
#include <stdbool.h>
struct task_struct;
static __attribute__((__noinline__, __used__)) bool ttwu_queue_wakelist(struct task_struct *p, int cpu, int wake_flags)
{
	/* Select the existing direct activation and on_cpu wait paths. */
	return false;
}

char LICENSE[] __attribute__((section("license"),used))="GPL";
