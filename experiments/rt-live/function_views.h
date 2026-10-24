/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_FUNCTION_VIEWS_H
#define RT_FUNCTION_VIEWS_H
#include <linux/types.h>
#ifndef RT_VIEW_CAPACITY
#define RT_VIEW_CAPACITY 2
#endif
struct rt_function_view_source { __u32 program,native_function,compiled_function; };
struct rt_function_view_native_source { __u32 native_function,replacement; };
struct rt_function_view_request {
 struct rt_function_view_source sources[RT_VIEW_CAPACITY];
 __u64 generation;
 __u32 source_bytes,program_type;
 __s32 result;
};
#endif
