/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_SEGCBLIST_COMPONENT_H
#define RT_SEGCBLIST_COMPONENT_H
#include "segcblist_types.h"
/* Scalar selectors describe pointers for observation; live links stay pointers. */
struct rt_segcblist_view {
 unsigned long calls,batches,seq[4];
 long lengths[4],total;
 unsigned tails[4],head,next[8],null_functions,flags,accelerated,ready;
};
struct rt_segcblist_storage {
 struct rcu_segcblist list;
 struct callback_head nodes[8];
 struct rt_segcblist_view view;
 unsigned magic;
};
struct rt_segcblist_request {
 unsigned long base,advance,accelerate;
 unsigned reset,pattern,hold,before,after;
 struct rt_segcblist_view result;
};
struct rt_segcblist_hold {unsigned long long entered,stop,timed_out;};
extern struct rt_segcblist_storage rt_segcblist_owned;
extern volatile struct rt_segcblist_hold rt_segcblist_hold;
int rt_segcblist_entry(struct rt_segcblist_request *);
#endif
