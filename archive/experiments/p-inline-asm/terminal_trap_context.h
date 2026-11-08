/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef P_TERMINAL_TRAP_CONTEXT_H
#define P_TERMINAL_TRAP_CONTEXT_H
#include <linux/types.h>
#include <linux/ioctl.h>
struct terminal_trap_request { __u32 function, seed; };
struct terminal_trap_call {
 __s32 program_fd;
 struct terminal_trap_request request;
};
struct terminal_trap_record {
 __s32 pid;
 __u32 observed, trap, signal;
 __u64 error, ip, flags;
};
#define TERMINAL_TRAP_CALL _IOW('T', 1, struct terminal_trap_call)
#define TERMINAL_TRAP_RECORD _IOR('T', 2, struct terminal_trap_record)
#endif
