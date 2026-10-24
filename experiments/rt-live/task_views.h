/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_TASK_VIEWS_H
#define RT_TASK_VIEWS_H
#include "function_views.h"
#ifndef RT_TASK_EXPORTS
#define RT_TASK_EXPORTS 8
#endif
struct rt_task_request {
 union {
  struct rt_function_view_source sources[RT_TASK_EXPORTS];
  struct rt_function_view_native_source native_sources[RT_TASK_EXPORTS];
 };
 struct rt_function_view_source updates[RT_TASK_EXPORTS];
 __u64 generation;
 __u32 operation, count, update_count;
 __s32 descriptor, result;
 __s32 pidfd, expected_descriptor;
};
#endif
