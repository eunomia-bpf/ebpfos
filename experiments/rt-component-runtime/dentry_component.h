/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_DENTRY_COMPONENT_H
#define RT_DENTRY_COMPONENT_H
#ifdef __cplusplus
// Keep Linux C typedefs separate from libc and preserve the C bool spelling.
namespace rt_dentry_source {
typedef bool rt_dentry_bool;
#pragma push_macro("bool")
#pragma push_macro("_Bool")
#undef bool
#undef _Bool
#define bool rt_dentry_bool
#define _Bool rt_dentry_bool
#pragma clang diagnostic push
#pragma clang diagnostic ignored "-Wignored-attributes"
#include "dentry_types.h"
#pragma clang diagnostic pop
#pragma pop_macro("_Bool")
#pragma pop_macro("bool")
}
using rt_dentry_source::proc_inode;
using rt_dentry_source::inode_operations;
using rt_dentry_source::dentry;
using rt_dentry_source::pid;
using rt_dentry_source::hlist_node;
using rt_dentry_source::inode;
#else
#include "dentry_types.h"
#endif
struct rt_dentry_view {
 unsigned long calls,batches;
 unsigned mode,iflags,opflags_before,opflags,kind,remove,live,null_inode;
};
struct rt_dentry_storage {
 struct proc_inode proc;
 struct inode_operations operations;
 struct dentry dentry;
 struct pid pid;
 struct hlist_node task;
 struct rt_dentry_view view;
 unsigned long marker;
} __attribute__((aligned(64)));
struct rt_dentry_request {
 unsigned long long base,probe;
 long long feed;
 unsigned reset,pattern,hold,before,after;
 struct rt_dentry_view result;
};
struct rt_dentry_hold {unsigned long long entered,stop,timed_out;};
extern struct rt_dentry_storage rt_dentry_owned;
extern volatile struct rt_dentry_hold rt_dentry_hold;
int rt_dentry_entry(struct rt_dentry_request *);
#endif
