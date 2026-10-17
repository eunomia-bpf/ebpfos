/* SPDX-License-Identifier: GPL-2.0 */
#ifndef PX3_FAULT_STORE_ABI_H
#define PX3_FAULT_STORE_ABI_H
#include <linux/types.h>
#define PX3_CASES 6
#define PX3_CALLS 128
#define PX3_SOURCE_INITIAL 0x1122334455667788ULL
#define PX3_OUTPUT_INITIAL 0x8877665544332211ULL
struct px3_cell {
 __u64 calls, writes;
 volatile __u64 destination;
 __u64 value;
 __s64 status;
 __u64 disagree;
};
struct px3_compiled { struct px3_cell cell[PX3_CASES]; };
struct px3_request {
 struct px3_compiled native;
 __u32 mapped, guard_unmapped, failures, reserved;
};
#define PX3_RUN _IOR(0xe6, 12, struct px3_request)
#endif
