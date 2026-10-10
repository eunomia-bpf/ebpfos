/* SPDX-License-Identifier: GPL-2.0 */
#ifndef PX3_SYSCALL_USER_STRINGS_H
#define PX3_SYSCALL_USER_STRINGS_H
#include <linux/types.h>
struct px3_state {
 __u64 address, task, calls;
 __s32 status;
 __u32 armed, irq_disabled, interrupt, changed_state, reserved;
 unsigned char output[32];
};
#define PX3_ARM _IOW(0xeb, 1, struct px3_state)
#define PX3_READ _IOR(0xeb, 2, struct px3_state)
#endif
