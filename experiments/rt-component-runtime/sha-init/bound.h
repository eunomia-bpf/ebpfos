/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_SHA_BOUND_H
#define RT_SHA_BOUND_H
#include "fixture.h"
struct rt_sha_bound_request { unsigned algorithm,before,after; };
int rt_sha_bound_entry(struct rt_sha_bound_request *);
#endif
