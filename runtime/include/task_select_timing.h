/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_TASK_SELECT_TIMING_H
#define RT_TASK_SELECT_TIMING_H
#include <linux/types.h>
/* Optional cold-control observation. No field is read by ordinary calls. */
struct rt_task_select_timing {
 __u64 sequence,begin_ns,end_ns,clock_begin_ns,clock_end_ns;
 __s32 descriptor,result;
};
#endif
