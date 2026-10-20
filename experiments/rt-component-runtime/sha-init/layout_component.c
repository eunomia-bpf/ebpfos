/* SPDX-License-Identifier: GPL-2.0-only */
#include "layout_types.h"
#ifndef RT_SHA_VARIANT
#define RT_SHA_VARIANT 1
#endif
extern void sha256_init(struct sha256_ctx *);
#ifdef RT_SHA_LAYOUT_NEW
#ifdef EBPFOS_LOAD_NATIVE_ORACLE
/* Independent oracle: original native Linux operates on an original typed
 * context. The test adapter projects retained fields, without source relayout. */
extern void sha224_init(struct sha224_ctx *);
#else
extern void sha224_init(struct sha224_ctx_v2 *);
#endif
struct sha224_ctx_v2 rt_sha_new_owned __attribute__((section(".data.sha.new")))={0};
#define APPLY_SECTION __attribute__((section("freplace/rt_sha_apply"),used))
#else
extern void sha224_init(struct sha224_ctx *);
struct sha224_ctx rt_sha224_owned __attribute__((section(".data.sha.old")))={0};
#define APPLY_SECTION
#endif
#if !defined(EBPFOS_LOAD_NATIVE_ORACLE) || !defined(RT_SHA_LAYOUT_NEW)
struct sha256_ctx rt_sha256_owned __attribute__((section(".data.sha256")))={0};
struct rt_sha_counters rt_sha_counters __attribute__((section(".data.sha.counts")))={0};
#endif
APPLY_SECTION __attribute__((noinline)) unsigned rt_sha_apply(unsigned algorithm)
{
 if(algorithm)sha256_init(&rt_sha256_owned);
 else {
#ifdef RT_SHA_LAYOUT_NEW
#ifdef EBPFOS_LOAD_NATIVE_ORACLE
  struct sha224_ctx original={.ctx=rt_sha_new_owned.ctx};
  sha224_init(&original);rt_sha_new_owned.ctx=original.ctx;
#else
  sha224_init(&rt_sha_new_owned);
#endif
#else
  sha224_init(&rt_sha224_owned);
#endif
 }
 ++rt_sha_counters.calls;rt_sha_counters.last=algorithm;
 return RT_SHA_VARIANT;
}
char rt_sha_license[] __attribute__((section("license"),used))="GPL";
