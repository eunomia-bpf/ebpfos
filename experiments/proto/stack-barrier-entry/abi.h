/* SPDX-License-Identifier: GPL-2.0 */
#ifndef PX3_STACK_ABI_H
#define PX3_STACK_ABI_H
#include <linux/types.h>
#define PX3_ROUNDS 7
#define PX3_CALLS 100000
#define PX3_HIST 512
struct px3_sample { __u32 variant, round; __u64 elapsed_ns, errors; };
struct px3_nested {
 __u64 task_calls, task_errors, timer_calls, timer_errors;
 __u64 not_hard, irq_enabled, changed_state, missing_regs, text_hits;
 __u32 text_bytes, cpu;
 __u64 offsets[PX3_HIST];
};
struct px3_request {
 __s32 fd[4]; __u32 compiled;
 struct px3_sample samples[2 * PX3_ROUNDS];
 struct px3_nested nested[2];
};
#define PX3_RUN _IOWR(0xe5, 1, struct px3_request)
#endif
