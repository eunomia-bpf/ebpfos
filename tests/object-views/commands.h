/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_OBJECT_TEST_COMMANDS_H
#define RT_OBJECT_TEST_COMMANDS_H
#include <linux/ioctl.h>
#include <linux/types.h>
#define RT_OBJECT_WORK _IO('R', 0)
#define RT_OBJECT_FRESH _IO('R', 1)
#define RT_OBJECT_HOLD _IO('R', 2)
#define RT_OBJECT_ENTERED _IO('R', 3)
#define RT_OBJECT_RELEASE _IO('R', 4)
#define RT_OBJECT_FAULT _IO('R', 5)
#define RT_OBJECT_CLEAR_TASK _IO('R', 6)
struct rt_object_context {
 __s32 descriptor;
 __u32 calls, worker_kernel, interrupt_hard, worker_pid, caller_pid, errors;
 __u32 worker_private, interrupt_private;
 __s64 worker_held, worker_fresh, interrupt_held, interrupt_fresh;
};
#define RT_OBJECT_CONTEXT _IOWR('R', 7, struct rt_object_context)
struct rt_object_tables {
 __u64 descriptors;
 __u32 count, shared_tables, kernel_worker, errors;
 __u64 shared_bytes, copy_bytes, calls;
 __s64 version;
};
#define RT_OBJECT_TABLES _IOWR('R', 8, struct rt_object_tables)
#define RT_OBJECT_MAX_FILES 512
#endif
