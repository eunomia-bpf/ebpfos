/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_SEEK_CONTROL_H
#define RT_SEEK_CONTROL_H
#include <linux/types.h>
struct seek_context {
 __s64 descriptor,result,position,worker_new_result;
 __u64 worker_mm,irq_hard;
 __s64 irq_result;
};
#define SEEK_CONTEXT 0x7601
#define SEEK_CLEAR 0x7602
#endif
