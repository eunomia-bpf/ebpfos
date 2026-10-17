// SPDX-License-Identifier: GPL-2.0
#ifndef PX3_USER_MEMORY_ABI_H
#define PX3_USER_MEMORY_ABI_H
#include <linux/types.h>
struct entry {
 __u64 address;
 __u64 value;
 __u64 task;
 __s32 status;
 __u32 uncopied;
};
struct command {
 struct entry entry;
 __u32 mode;
 __u32 program_fd;
 __u32 context_bytes;
 __u32 reserved;
};
#define PX3_USER_INVOKE _IOWR(0xe7, 1, struct command)
#endif
