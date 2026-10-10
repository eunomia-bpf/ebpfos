/* SPDX-License-Identifier: GPL-2.0 */
#ifndef PX3_BTF_FAULT_ABI_H
#define PX3_BTF_FAULT_ABI_H
#include <linux/types.h>
#define PX3_CASES 10
#define PX3_CALLS 64
#define PX3_INITIAL 0x1122334455667788ULL
struct px3_cell { __u64 calls, value, errors; __s64 status; };
struct px3_compiled { struct px3_cell cell[PX3_CASES]; };
struct px3_answer { __u64 value; __u32 status, reserved; };
struct px3_request {
 struct px3_answer answer[PX3_CASES];
 __u32 mapped, guard_unmapped, failures, reserved;
};
#define PX3_RUN _IOR(0xe6, 10, struct px3_request)
#endif
