/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_FAIR_COMPONENT_H
#define RT_FAIR_COMPONENT_H
#include "fair_types.h"
struct rt_fair_view {
 unsigned long calls,batches;
 u64 zero,weight,current_vruntime,current_weight,average,probe;
 s64 weighted;
 unsigned shift,current,on_rq,eligible;
};
struct rt_fair_storage {
 struct cfs_rq rq;
 struct sched_entity entity;
 struct rt_fair_view view;
 unsigned long marker;
} __attribute__((aligned(64)));
struct rt_fair_request {
 u64 base,probe;
 s64 feed;
 unsigned reset,pattern,hold,before,after;
 struct rt_fair_view result;
};
struct rt_fair_hold {unsigned long long entered,stop,timed_out;};
extern struct rt_fair_storage rt_fair_owned;
extern volatile struct rt_fair_hold rt_fair_hold;
int rt_fair_entry(struct rt_fair_request *);
#endif
