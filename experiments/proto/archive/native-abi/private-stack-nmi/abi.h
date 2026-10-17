/* SPDX-License-Identifier: GPL-2.0 */
#ifndef PX3_PRIVATE_NMI_ABI_H
#define PX3_PRIVATE_NMI_ABI_H
#include <linux/types.h>
#define PX3_CALLS 256
struct px3_stats { __u64 calls[2], errors[2]; };
struct px3_request {
 __s32 fd[2]; __u32 mode, cpu, stack_depth, private_outer, private_inner;
 __u64 task_attempts, nmi_attempts, fires, timeouts, not_nmi, irq_enabled, changed_state;
 __u64 outer_live, missing_regs, elapsed_ns;
 struct px3_stats native;
};
#define PX3_RUN _IOWR(0xe7, 1, struct px3_request)
#endif
