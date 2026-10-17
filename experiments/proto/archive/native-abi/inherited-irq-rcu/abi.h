/* SPDX-License-Identifier: GPL-2.0 */
#ifndef PX3_INHERITED_ABI_H
#define PX3_INHERITED_ABI_H
#include <linux/types.h>
#define PX3_VARIANTS 3
#define PX3_TASK_CALLS 4096
#define PX3_TIMER_TICKS 256
#define PX3_TICK_CALLS 32
struct px3_bind { __s32 fd[PX3_VARIANTS]; };
struct px3_measure {
 __u64 calls, wrong_value, changed_irq, changed_rcu, changed_preempt;
 __u64 hard, irq_disabled, watching, total_ns, max_ns;
 __s32 rcu_min, rcu_max;
};
struct px3_results { struct px3_measure task[PX3_VARIANTS], timer[PX3_VARIANTS]; };
#define PX3_BIND _IOW(0xe6, 1, struct px3_bind)
#define PX3_RESULTS _IOR(0xe6, 2, struct px3_results)
#endif
