/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_PROTECTION_COMPONENT_H
#define RT_PROTECTION_COMPONENT_H
#ifdef __cplusplus
// Keep Linux C typedefs separate from libc and preserve the C bool spelling.
namespace rt_protection_source {
typedef bool rt_protection_bool;
#pragma push_macro("bool")
#pragma push_macro("private")
#undef private
#define private rt_protection_private
#pragma push_macro("_Bool")
#undef bool
#undef _Bool
#define bool rt_protection_bool
#define _Bool rt_protection_bool
#pragma clang diagnostic push
#pragma clang diagnostic ignored "-Wignored-attributes"
#include "protection_types.h"
#pragma clang diagnostic pop
#pragma pop_macro("_Bool")
#pragma pop_macro("bool")
#pragma pop_macro("private")
}
using rt_protection_source::vm_area_struct;
using rt_protection_source::vm_operations_struct;
using rt_protection_source::file;
using rt_protection_source::address_space;
using rt_protection_source::inode;
using rt_protection_source::super_block;
using rt_protection_source::backing_dev_info;
#else
#include "protection_types.h"
#endif
struct rt_protection_view {
 unsigned long calls,batches,flags,initial,capabilities,file_present,mapping_present,host_present,ops_present,first,stored,last;
};
struct rt_protection_storage {
 struct vm_area_struct vma;
 struct vm_operations_struct ops;
 struct file file;
 struct address_space mapping;
 struct inode inode;
 struct super_block super;
 struct backing_dev_info bdi;
 struct rt_protection_view view;
 unsigned long marker;
} __attribute__((aligned(64)));
struct rt_protection_request {
 unsigned long long base,probe;
 long long feed;
 unsigned reset,pattern,hold,before,after;
 struct rt_protection_view result;
};
struct rt_protection_hold {unsigned long long entered,stop,timed_out;};
extern struct rt_protection_storage rt_protection_owned;
extern volatile struct rt_protection_hold rt_protection_hold;
int rt_protection_entry(struct rt_protection_request *);
#endif
