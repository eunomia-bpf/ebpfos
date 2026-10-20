/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_SHA_LAYOUT_TYPES_H
#define RT_SHA_LAYOUT_TYPES_H
#include "fixture.h"
struct sha224_ctx_v2 {struct __sha256_ctx ctx;unsigned long long reserved;};
struct rt_sha_counters {unsigned calls,last;};
extern struct sha224_ctx rt_sha224_owned;
extern struct sha224_ctx_v2 rt_sha_new_owned;
extern struct sha256_ctx rt_sha256_owned;
extern struct rt_sha_counters rt_sha_counters;
int rt_migrate_forward(const struct sha224_ctx *,struct sha224_ctx_v2 *);
int rt_migrate_reverse(const struct sha224_ctx_v2 *,struct sha224_ctx *);
#endif
