/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_FUNCTION_SWITCH_TIMING_H
#define RT_FUNCTION_SWITCH_TIMING_H
#include <linux/types.h>
/* Optional cold-control observation; ordinary function calls never read it. */
struct rt_function_switch_timing {
 __u64 sequence,begin_ns,end_ns,clock_begin_ns,clock_end_ns;
 __u32 descriptor,from,to;
 __s32 result;
};
#endif
