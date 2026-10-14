/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_SIGNAL_COMPONENT_H
#define RT_SIGNAL_COMPONENT_H
#ifdef __cplusplus
// Keep Linux C typedefs separate from libc and preserve the C bool spelling.
namespace rt_signal_source {
typedef bool rt_signal_bool;
#pragma push_macro("bool")
#pragma push_macro("private")
#undef private
#define private rt_signal_private
#pragma push_macro("_Bool")
#undef bool
#undef _Bool
#define bool rt_signal_bool
#define _Bool rt_signal_bool
#pragma clang diagnostic push
#pragma clang diagnostic ignored "-Wignored-attributes"
#include "signal_types.h"
#pragma clang diagnostic pop
#pragma pop_macro("_Bool")
#pragma pop_macro("bool")
#pragma pop_macro("private")
}
using rt_signal_source::task_struct;
using rt_signal_source::signal_struct;
using rt_signal_source::pid;
using rt_signal_source::wait_opts;
using rt_signal_source::thread_info;
using rt_signal_source::sigpending;
using rt_signal_source::wait_queue_entry;
#else
#include "signal_types.h"
#endif
#ifdef __cplusplus
static_assert(sizeof(task_struct)==rt_signal_source::SOURCE_SIZE_task_struct,"task layout");
#else
_Static_assert(sizeof(struct task_struct)==SOURCE_SIZE_task_struct,"task layout");
#endif
struct rt_signal_view {
 unsigned long calls,batches,flags,jobctl,blocked,local,shared,type,wait_flags,first,wake,last;
};
struct rt_signal_storage {
 struct task_struct task,parent;
 struct signal_struct signal;
 struct pid pids[2];
 struct wait_opts wait;
 struct rt_signal_view view;
 unsigned long marker;
} __attribute__((aligned(64)));
struct rt_signal_request {
 unsigned long long base,probe;
 long long feed;
 unsigned reset,pattern,hold,before,after;
 struct rt_signal_view result;
};
struct rt_signal_hold {unsigned long long entered,stop,timed_out;};
extern struct rt_signal_storage rt_signal_owned;
extern volatile struct rt_signal_hold rt_signal_hold;
int rt_signal_entry(struct rt_signal_request *);
#endif
