/* SPDX-License-Identifier: GPL-2.0 */
#ifndef PX3_SYSCALL_USER_STORES_H
#define PX3_SYSCALL_USER_STORES_H
#include <linux/types.h>
struct px3_state {
 __u64 address, task, calls;
 __s32 status;
 __u32 armed, uncopied, irq_disabled, interrupt, changed_state;
};
#define PX3_ARM _IOWR(0xe9, 1, struct px3_state)
#define PX3_READ _IOR(0xe9, 2, struct px3_state)
#define PX3_COPY _IOWR(0xe9, 3, struct px3_state)
#endif
