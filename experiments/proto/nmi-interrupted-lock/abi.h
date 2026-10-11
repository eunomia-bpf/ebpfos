/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef NMI_INTERRUPTED_LOCK_ABI
#define NMI_INTERRUPTED_LOCK_ABI
#include <linux/types.h>
#include <linux/ioctl.h>
#define GATE_CALLS 64
#define GATE_CHANGED 0x55aa55aa55aa55aaULL
struct gate_cell { __u64 calls, acquired, denied, attempts, local_errors, value_errors; };
struct gate_stats {
 __u64 gate, payload, outer_calls, outer_errors, held_payload_errors, release_errors;
 struct gate_cell nmi[2];
};
struct gate_request {
 __u32 compiled, budget_index, cpu, pad;
 __u64 seed, fires, delivered, timeouts, not_nmi, irq_enabled, missing_regs, changed_state, outer_live, outer_errors;
 struct gate_stats native;
};
#define GATE_RUN _IOWR('g',0x74,struct gate_request)
#endif
