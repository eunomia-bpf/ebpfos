/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_HRTIMER_COMPONENT_H
#define RT_HRTIMER_COMPONENT_H
#ifdef __cplusplus
// BTF's C bool typedef needs a spelling that is not a C++ keyword.
typedef bool rt_hrtimer_bool;
#pragma push_macro("bool")
#pragma push_macro("_Bool")
#undef bool
#undef _Bool
#define bool rt_hrtimer_bool
#define _Bool rt_hrtimer_bool
#endif
#include "hrtimer_types.h"
#ifdef __cplusplus
#pragma pop_macro("_Bool")
#pragma pop_macro("bool")
#endif
struct rt_hrtimer_view {
 unsigned long calls,batches;
 ktime_t update_result,query_result,expires,soft_expires;
 unsigned active,softirq,next,soft_next,mask,null_functions;
 unsigned first[8],timer_base[8],queued[8];
 ktime_t clock_expires[8],offsets[8],timer_expires[8];
};
struct rt_hrtimer_storage {
 struct hrtimer_cpu_base cpu;
 struct hrtimer timers[8];
 struct rt_hrtimer_view view;
 unsigned long marker;
} __attribute__((aligned(64)));
struct rt_hrtimer_request {
 ktime_t base,delta;
 unsigned reset,pattern,hold,before,after,mask,index;
 struct rt_hrtimer_view result;
};
struct rt_hrtimer_hold {unsigned long long entered,stop,timed_out;};
extern struct rt_hrtimer_storage rt_hrtimer_owned;
extern volatile struct rt_hrtimer_hold rt_hrtimer_hold;
int rt_hrtimer_entry(struct rt_hrtimer_request *);
#endif
