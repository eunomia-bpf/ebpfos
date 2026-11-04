/* SPDX-License-Identifier: GPL-2.0 */
#ifndef PX3_PF_SCOPE_ABI_H
#define PX3_PF_SCOPE_ABI_H
#include <linux/types.h>
#define PX3_CASES 4
#define PX3_PHASES 3
#define PX3_CALLS 64
#define PX3_INITIAL 0x1122334455667788ULL
struct px3_cell {
 __u64 calls, value, errors, depth_error, rcu_error;
 __s64 status;
 __s32 before_min, before_max, after_min, after_max;
};
struct px3_compiled { struct px3_cell cell[2][PX3_PHASES][PX3_CASES]; };
struct px3_native_cell {
 __u64 calls, faults, value, wrong_value, load_context_changed, entry_context_changed;
 __s64 status;
 __u64 hard, irq_disabled, watching, atomic, handler_disabled;
 __s32 depth_min, depth_max;
};
struct px3_request {
 struct px3_native_cell cell[2][PX3_PHASES][PX3_CASES];
 __u32 cpu, timeout, mapped, guard_unmapped;
 __s32 entry_depth, exit_depth;
};
#define PX3_RUN _IOR(0xe6, 14, struct px3_request)
#endif
