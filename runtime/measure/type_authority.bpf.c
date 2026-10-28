// SPDX-License-Identifier: GPL-2.0-only
// These task-field writers are load-only tests, never attached or executed.
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>

struct task_struct {
	unsigned flags;
	int pid;
	struct task_struct *real_parent;
} __attribute__((preserve_access_index));

#ifndef CASE
#define CASE 0
#endif

#if CASE == 5
__attribute__((noinline)) static int writer(struct task_struct *task)
{
	task->pid = 0;
	return 0;
}
#endif

SEC("raw_tp/sys_enter") int entry(void *context)
{
	struct task_struct *task = bpf_get_current_task_btf();
#if CASE == 0
	task->flags = 0;
#elif CASE == 1
	task->pid = 0;
#elif CASE == 2
	task->real_parent = task;
#elif CASE == 3
	task->real_parent = (void *)1;
#elif CASE == 4
	*(unsigned *)&task->real_parent = 0;
#elif CASE == 5
	return writer(task);
#endif
	return 0;
}
char LICENSE[] SEC("license") = "GPL";
