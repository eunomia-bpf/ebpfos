/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_SHA_BOUND_H
#define RT_SHA_BOUND_H
#include "fixture.h"
struct rt_sha_bound_request { unsigned algorithm,before,after;
#ifdef RT_SHA_SWITCH
 unsigned hold,repeat;
#endif
};
#ifdef RT_SHA_SWITCH
struct rt_sha_hold {unsigned long long entered,stop,timed_out;};
extern volatile struct rt_sha_hold rt_sha_hold;
#endif
int rt_sha_bound_entry(struct rt_sha_bound_request *);
#endif
