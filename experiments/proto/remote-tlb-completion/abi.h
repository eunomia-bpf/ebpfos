/* SPDX-License-Identifier: GPL-2.0 */
#ifndef PX3_REMOTE_TLB_ABI_H
#define PX3_REMOTE_TLB_ABI_H
#include <linux/types.h>
#define PX3_ROUNDS 64
#define PX3_CELLS 6
#define PX3_A 0x1122334455667788ULL
#define PX3_B 0x8877665544332211ULL
#define PX3_PRE 0x5a5a5a5a5a5a5a5aULL
#define PX3_QUEUED 0x3c3c3c3c3c3c3c3cULL
#define PX3_POST 0xa5a5a5a5a5a5a5a5ULL
struct px3_cell {
 __u64 calls, queued, pending_returns, callbacks, callback_unlocked, callback_pending;
 __u64 callback_hard, callback_irq_disabled, callback_context_changed;
 __u64 warm_errors, pre_ack_errors, pre_read_a, pre_read_b, pre_write_a, pre_write_b;
 __u64 post_read_errors, post_write_errors, context_changed, errors, timeouts;
 __u64 early_read_a, early_read_b, early_write_a, early_write_b;
 __u64 early_value, early_a, early_b;
 __u64 warm, pre_value, post_value, pre_a, pre_b, post_a, post_b;
 __s32 before, after;
};
struct px3_request {
 struct px3_cell cell[PX3_CELLS];
 __u64 address, pfn_a, pfn_b, original_pte, b_pte;
 __s32 carrier_error;
};
#define PX3_RUN _IOWR(0xe6, 20, struct px3_request)
#endif
