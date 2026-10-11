/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef CROSS_CPU_FRAMES_ABI_H
#define CROSS_CPU_FRAMES_ABI_H
#include <linux/types.h>
#define FRAME_ROUNDS 64
struct frame_cell {
 __u64 calls, child_calls, local_errors, child_errors, parent_errors;
};
struct frame_counts { struct frame_cell cpu[4]; };
struct frame_request {
 __s32 fd; __u32 compiled, task_cpu;
 __u32 frame_depth[2], frame_private[2], distinct_cpu_bases[2], distinct_frames;
 __u64 attempts, fires, timeouts[4], delivered[4], overlap[4];
 __u64 not_nmi[4], irq_enabled[4], changed_state[4], missing_regs[4];
 struct frame_counts native;
};
#define FRAME_RUN _IOWR(0xe8,2,struct frame_request)
#endif
