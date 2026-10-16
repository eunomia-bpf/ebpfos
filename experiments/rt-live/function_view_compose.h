/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_FUNCTION_VIEW_COMPOSE_H
#define RT_FUNCTION_VIEW_COMPOSE_H
#include <linux/types.h>
struct rt_function_view_import { __u32 view, native_function; };
struct rt_function_view_composition {
 struct rt_function_view_import imports[2];
 __u64 generation;
 __u32 base, import_bytes;
 __s32 result;
};
#endif
