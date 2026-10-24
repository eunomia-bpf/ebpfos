/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_MEMORY_PROBE_H
#define RT_MEMORY_PROBE_H
#include <linux/types.h>
struct memory_probe {
 __s64 descriptor;
 __u64 table,view,table_bytes,view_bytes,generation,members;
 __u64 live_tables,live_bytes,allocations,frees;
};
#define MEMORY_PROBE 0x7701
#define MEMORY_CLEAR 0x7702
#ifdef __KERNEL__
struct file;
void ebpfos_test_table_alloc(void *pointer);
void ebpfos_test_table_free(void *pointer);
void ebpfos_test_file_memory(struct file *file,struct memory_probe *probe);
#endif
#endif
