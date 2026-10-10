/* SPDX-License-Identifier: GPL-2.0 */
#ifndef PX3_TLB_IMMEDIATE_ABI_H
#define PX3_TLB_IMMEDIATE_ABI_H
#include <linux/types.h>
#define PX3_ROUNDS 128
#define PX3_CELLS 48
#define PX3_A 0x1122334455667788ULL
#define PX3_B 0x8877665544332211ULL
#define PX3_SENTINEL 0xdeadbeefcafef00dULL
#define PX3_WRITE 0x5a5a5a5a5a5a5a5aULL
/* Targets: 0 A/read-only; 1 absent; 2 B/read-write. */
struct px3_cell {
 __u64 calls, errors, context_changed, hard, irq_disabled, warm_errors;
 __u64 read_a, read_b, read_faults, write_a, write_b, write_faults;
 __u64 stale_reads, stale_writes, warm, value, a, b;
 __s64 read_status, store_status;
 __s32 before, after;
};
struct px3_mapping {
 __u64 address, pfn_a, pfn_b, original_pte, ro_pte, b_pte, cr0, cr4;
 __s32 parent_depth;
 __u32 mapped;
};
struct px3_request {
 struct px3_cell cell[PX3_CELLS];
 struct px3_mapping mapping[4];
};
#define PX3_RUN _IOWR(0xe6, 19, struct px3_request)
#endif
