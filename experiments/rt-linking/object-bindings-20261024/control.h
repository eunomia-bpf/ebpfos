/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_OBJECT_CONTROL_H
#define RT_OBJECT_CONTROL_H
#include <linux/types.h>
enum { OV_CREATE=0x7501, OV_SELECT, OV_ASYNC, OV_STATS, OV_GLOBAL_OPEN, OV_GLOBAL_SWITCH };
struct object_request {
 __u64 version, descriptor, generation, calls[2], bytes, result, has_mm;
 __u64 view_bytes, operations_bytes, native_id, target_id, iterations, elapsed_ns;
};
#endif
