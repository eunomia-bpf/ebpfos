/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef NMI_FAULT_READ_ABI
#define NMI_FAULT_READ_ABI
#include <linux/types.h>
#include <linux/ioctl.h>
#define READ_CASES 10
#define READ_CALLS 64
#define READ_INITIAL 0x1122334455667788ULL
struct read_answer { __u64 value; __s64 status; __u64 local_errors; };
struct read_cell { __u64 calls, errors, local_errors, value; __s64 status; };
struct read_counts { struct read_cell cell[READ_CASES]; };
struct read_request {
 __u32 compiled, index, cpu, mapped, guard_unmapped, pad;
 __u64 fires, delivered, timeouts, not_nmi, irq_enabled, missing_regs;
 __u64 changed_state, cr2_changes, cr2_restore_errors;
 struct read_cell native;
};
#define READ_RUN _IOWR('r',0x73,struct read_request)
#endif
