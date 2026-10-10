/* SPDX-License-Identifier: GPL-2.0 */
#ifndef PX3_PRIVATE_ABI_H
#define PX3_PRIVATE_ABI_H
#include <linux/types.h>
#define PX3_CALLS 100000
#define PX3_HIST 1024
struct px3_stats { __u64 calls[2], errors[2]; };
struct px3_request {
 __s32 fd[2]; __u32 mode, cpu, text_bytes;
 __u64 task_attempts, timer_attempts, text_hits, missing_regs;
 __u64 not_hard, irq_enabled, changed_state, elapsed_ns;
 struct px3_stats native;
 __u64 offsets[PX3_HIST];
};
#define PX3_RUN _IOWR(0xe6, 1, struct px3_request)
#endif
