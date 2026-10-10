/* SPDX-License-Identifier: GPL-2.0 */
#ifndef PX3_NARROW_ABI_H
#define PX3_NARROW_ABI_H
#include <linux/types.h>
#define PX3_CASES 13
#define PX3_CALLS 32
#define PX3_INITIAL 0x1122334455667788ULL
struct px3_cell { __u64 calls, value, errors; };
struct px3_compiled { struct px3_cell cell[PX3_CASES]; };
struct px3_answer { __u64 value; __u32 status, reserved; };
struct px3_request {
 struct px3_answer answer[PX3_CASES];
 __u32 variant, mapped, guard_unmapped, failures;
};
#define PX3_RUN _IOWR(0xe6, 11, struct px3_request)
#endif
