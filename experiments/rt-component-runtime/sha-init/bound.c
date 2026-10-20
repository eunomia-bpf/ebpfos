/* SPDX-License-Identifier: GPL-2.0-only */
#include "bound.h"
extern void sha256_init(struct sha256_ctx *);
extern void sha224_init(struct sha224_ctx *);
#ifndef RT_SHA_VARIANT
#define RT_SHA_VARIANT 1
#endif
#if defined(EBPFOS_LOAD_NATIVE_ORACLE) && RT_SHA_VARIANT==2
extern struct rt_sha_state rt_sha_owned;
#else
struct rt_sha_state rt_sha_owned;
#endif
#ifdef RT_SHA_EXTENSION
#define APPLY_SECTION __attribute__((section("freplace/rt_sha_apply"),used))
#else
#define APPLY_SECTION
#endif
/* This test caller is also the typed interface for the pair of Linux exports.
 * No switching state is read on this direct call path. */
APPLY_SECTION __attribute__((noinline))
unsigned rt_sha_apply(unsigned algorithm)
{
 if(algorithm)sha224_init(&rt_sha_owned.sha224);
 else sha256_init(&rt_sha_owned.sha256);
 ++rt_sha_owned.calls;rt_sha_owned.last=algorithm;
 return RT_SHA_VARIANT;
}
char rt_sha_license[] __attribute__((section("license"),used))="GPL";
