// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>

struct task_struct {
	unsigned flags;
	int pid;
	struct task_struct *real_parent;
} __attribute__((preserve_access_index));

/* Load-only fixtures: these programs are never attached or executed. */
SEC("raw_tp/sys_enter") int entry(void *context)
{
	struct task_struct *task = bpf_get_current_task_btf();
#if KIND == 0
	task->flags = 0;
#elif KIND == 1
	task->pid = 0;
#elif KIND == 2
	task->real_parent = task;
#elif KIND == 3
	task->real_parent = (void *)1;
#elif KIND == 4
	*(unsigned *)&task->real_parent = 0;
#endif
	return 0;
}
char _license[] SEC("license") = "GPL";
