/* SPDX-License-Identifier: GPL-2.0 */
#ifndef PX3_RCU_POINTER_ABI_H
#define PX3_RCU_POINTER_ABI_H
#include <linux/types.h>
#define PX3_PHASES 3
#define PX3_CALLS 512
#define PX3_VARIANTS 4
struct px3_cell {
 __u64 calls, wrong_value, storage_error, depth_error;
 __s32 before_min, before_max, inside_min, inside_max, after_min, after_max;
};
struct px3_compiled { struct px3_cell cell[2][PX3_PHASES]; };
struct px3_native_cell {
 __u64 calls, changed_irq, changed_rcu, changed_preempt;
 __u64 hard, irq_disabled, watching;
 __s32 depth_min, depth_max;
};
struct px3_request {
 struct px3_native_cell cell[2][PX3_PHASES];
 __u32 cpu, timeout;
};
#define PX3_RUN _IOR(0xe6, 9, struct px3_request)
#endif
