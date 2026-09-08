/* SPDX-License-Identifier: GPL-2.0 */
/* Compile member and per-CPU identities from the pinned Linux headers. */
#include <linux/sched.h>
#include <linux/sched/task.h>
void __attribute__((always_inline))
__ebpfos_successor_set_task_context(unsigned int preempt, unsigned int flags)
{
    __preempt_count = preempt;
    init_task.flags = flags;
}
