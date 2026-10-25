/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_NATIVE_ENTRIES_H
#define RT_NATIVE_ENTRIES_H
#include <linux/types.h>
#ifndef RT_NATIVE_CAPACITY
#define RT_NATIVE_CAPACITY 1
#endif
struct ebpfos_native_function_link { __u32 native_function, first_function, second_function; };
struct rt_native_request {
 __u32 operation,count,from,to,atomic,btf_fd,generation;
 __s32 result,descriptor,state;
 __u64 clock_begin,clock_end,begin,end,address;
 unsigned char bytes[5];
 struct ebpfos_native_function_link entries[RT_NATIVE_CAPACITY];
};
#endif
