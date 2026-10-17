/* SPDX-License-Identifier: GPL-2.0 */
#ifndef PX3_TASK_REGISTERS_H
#define PX3_TASK_REGISTERS_H
#include <linux/types.h>
struct px3_frame {
 __u64 args[6], orig_ax, ax, ip, sp, flags;
 __u16 cs, ss;
 __u32 same_frame;
};
struct px3_state { __u64 task, calls; __u32 armed, reserved; struct px3_frame frame; };
#define PX3_ARM _IOW(0xea, 1, struct px3_state)
#define PX3_READ _IOR(0xea, 2, struct px3_state)
#endif
