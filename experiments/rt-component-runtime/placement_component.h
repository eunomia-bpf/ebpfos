/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_PLACEMENT_COMPONENT_H
#define RT_PLACEMENT_COMPONENT_H
#include "placement_types.h"
struct rt_placement_view {
 unsigned long calls,batches;
 u64 zero,weight,current_vruntime,current_weight,average,probe;
 s64 weighted;
 u64 placed_vruntime,deadline,slice,inv_weight,config;
 s64 lag;
 unsigned shift,current,on_rq,eligible,flags,relative,custom,features,queued;
};
struct rt_placement_storage {
 struct cfs_rq rq;
 struct sched_entity target,current,queued;
 struct rt_placement_view view;
 unsigned long marker;
} __attribute__((aligned(64)));
struct rt_placement_request {
 u64 base,probe;
 s64 feed;
 unsigned reset,pattern,hold,before,after;
 struct rt_placement_view result;
};
struct rt_placement_hold {unsigned long long entered,stop,timed_out;};
extern struct rt_placement_storage rt_placement_owned;
extern volatile struct rt_placement_hold rt_placement_hold;
int rt_placement_entry(struct rt_placement_request *);
#endif
