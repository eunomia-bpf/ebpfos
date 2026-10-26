/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_OPERATIONS_CONTROL_H
#define RT_OPERATIONS_CONTROL_H
#include <linux/types.h>
enum { RT_OP_PREPARE = 0x7621, RT_OP_CALL, RT_OP_DROP, RT_OP_REVOKE, RT_OP_SELECTED };
struct rt_operations_request {
 __s32 descriptor, result;
 __u32 kind, variant, bound, wrong_size;
 __u64 generation, value, original, selected, preserved, worker_has_mm;
};
#endif
