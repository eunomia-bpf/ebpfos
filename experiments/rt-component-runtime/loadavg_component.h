/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_LOADAVG_COMPONENT_H
#define RT_LOADAVG_COMPONENT_H
#ifdef __cplusplus
// Keep Linux C typedefs separate from libc and preserve the C bool spelling.
namespace rt_loadavg_source {
typedef bool rt_loadavg_bool;
#pragma push_macro("bool")
#pragma push_macro("_Bool")
#undef bool
#undef _Bool
#define bool rt_loadavg_bool
#define _Bool rt_loadavg_bool
#pragma clang diagnostic push
#pragma clang diagnostic ignored "-Wignored-attributes"
#include "loadavg_types.h"
#pragma clang diagnostic pop
#pragma pop_macro("_Bool")
#pragma pop_macro("bool")
}
using rt_loadavg_source::rq;
using rt_loadavg_source::atomic64_t;
#else
#include "loadavg_types.h"
#endif
#ifdef __cplusplus
static_assert(sizeof(rq)==rt_loadavg_source::SOURCE_SIZE_rq,"runqueue layout");
#else
_Static_assert(sizeof(struct rq)==SOURCE_SIZE_rq,"runqueue layout");
#endif
struct rt_loadavg_view {
 unsigned long calls,batches,clock,global_update,tasks,running,uninterruptible,local_update,local_active,load1,load5,load15;
};
struct rt_loadavg_storage {
 struct rq rq;
 struct rt_loadavg_view view;
 unsigned long marker;
} __attribute__((aligned(64)));
struct rt_loadavg_request {
 unsigned long long base,probe;
 long long feed;
 unsigned reset,pattern,hold,before,after;
 struct rt_loadavg_view result;
};
struct rt_loadavg_hold {unsigned long long entered,stop,timed_out;};
extern struct rt_loadavg_storage rt_loadavg_owned;
extern volatile struct rt_loadavg_hold rt_loadavg_hold;
int rt_loadavg_entry(struct rt_loadavg_request *);
#endif
