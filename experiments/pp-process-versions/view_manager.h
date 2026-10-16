/* SPDX-License-Identifier: GPL-2.0-only */
#pragma once
#include <linux/types.h>
#define PP_VIEW_SOURCE_CAPACITY 2
struct pp_view_source { __u32 program,native_function,compiled_function; };
struct pp_view_request {
 struct pp_view_source sources[PP_VIEW_SOURCE_CAPACITY];
 __u64 generation;
 __u32 source_bytes,program_type;
 __s32 result;
};
