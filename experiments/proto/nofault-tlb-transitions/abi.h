/* SPDX-License-Identifier: GPL-2.0 */
#ifndef PX3_TLB_ABI_H
#define PX3_TLB_ABI_H
#include <linux/types.h>
#define PX3_ROUNDS 16
#define PX3_CELLS 80
#define PX3_SLOTS 128
#define PX3_A 0x1122334455667788ULL
#define PX3_B 0x8877665544332211ULL
#define PX3_SENTINEL 0xdeadbeefcafef00dULL
#define PX3_WRITE 0x5a5a5a5a5a5a5a5aULL
/* States: 0 initial A/RW; 1 A/RO; 2 absent; 3 B/RW; 4 restored A/RW. */
struct px3_cell {
 __u64 calls, errors, depth_error, rcu_error, stale_reads;
 __u64 read_a, read_b, read_faults, value;
 __s64 status;
 __s32 before, after;
};
struct px3_compiled { struct px3_cell cell[PX3_SLOTS]; };
struct px3_native_cell {
 __u64 calls, errors, context_changed, hard, irq_disabled;
 __u64 read_a, read_b, read_faults, write_a, write_b, write_faults;
 __u64 stale_reads, stale_writes, value, a, b;
 __s64 read_status, store_status;
 __s32 before, after, rcu;
};
struct px3_request {
 struct px3_native_cell cell[PX3_CELLS];
 __u64 address, pfn_a, pfn_b, flush_calls;
 __u32 mapped, wp;
};
#define PX3_RUN _IOWR(0xe6, 18, struct px3_request)
#endif
