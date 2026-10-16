/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_FUNCTION_ENTRIES_H
#define RT_FUNCTION_ENTRIES_H
#include <linux/types.h>
#ifndef RT_ENTRY_CAPACITY
#define RT_ENTRY_CAPACITY 1
#endif
#ifdef RT_INDEPENDENT_OBJECTS
#define ebpfos_function_entry ebpfos_function_link
struct ebpfos_function_link {
 __u32 native_function, compiled_function, first, second;
};
#else
struct ebpfos_function_entry { __u32 native_function, compiled_function; };
#endif
struct rt_entry_request {
 __u32 operation, first, second, from, to, count;
 __s32 result, state, descriptor, recovery;
 __u64 probe_address, probe_first, probe_second;
 __s32 probe_result;
 struct ebpfos_function_entry entries[RT_ENTRY_CAPACITY];
};
#endif
