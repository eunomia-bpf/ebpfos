/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef P_DIRECT_SLOT_H
#define P_DIRECT_SLOT_H
#include <linux/ioctl.h>
#include <linux/types.h>
#define P_STEP_OBJECT 0x5053544550000001ULL
#define P_STEP_CHILD (P_STEP_OBJECT + 1)
#define P_STEP_ROLE 1ULL
#define P_ITERATIONS 1000000ULL
struct p_step_call {
	__u64 iterations, seed;
	__u32 result;
	__s32 error;
};
struct p_step_counts {
	__u64 entries, starts, completed, value;
	__u64 cpu_errors, child_errors;
	volatile __u64 limit;
	__u32 cpu;
#ifdef P_POINTER_STEP
	__u8 bytes[1026];
#endif
};
#define P_STEP_CALL _IOWR('P', 20, struct p_step_call)
#endif
