/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_OBJECT_VIEWS_H
#define RT_OBJECT_VIEWS_H
#include <linux/types.h>
#ifndef RT_OBJECT_CAPACITY
#define RT_OBJECT_CAPACITY 32
#endif
struct rt_object_source { __u32 native_function, replacement; };
struct rt_verified_object_source { __u32 program, native_function, compiled_function; };
struct rt_object_import { __u32 view, native_function; };
struct rt_object_table { __u32 type; char symbol[128]; };
struct rt_object_request {
 __u32 operation, count, native_btf, program_type;
 __u64 generation;
 __s32 descriptor, result;
 struct rt_object_source sources[RT_OBJECT_CAPACITY];
 struct rt_verified_object_source verified[RT_OBJECT_CAPACITY];
 struct rt_object_import imports[RT_OBJECT_CAPACITY];
 struct rt_object_table tables[RT_OBJECT_CAPACITY];
};
#endif
