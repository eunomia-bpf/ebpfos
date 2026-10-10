/* SPDX-License-Identifier: GPL-2.0 */
#ifndef PX3_USER_STORE_CONTEXT_H
#define PX3_USER_STORE_CONTEXT_H
#include <linux/types.h>
struct px3_output {
 __u64 calls, task;
 __s32 status;
 __u32 reserved;
};
struct px3_request {
 __u64 address, task;
 __u32 kind, compiled;
 __s32 status;
 __u32 calls, cpu, timeout, irq_disabled, interrupt, hard, has_mm, same_task, changed_state;
 __s32 pagefault_before, pagefault_after, rcu_before, rcu_after;
 __u32 preempt_before, preempt_after;
};
#define PX3_RUN _IOWR(0xec, 1, struct px3_request)
#endif
