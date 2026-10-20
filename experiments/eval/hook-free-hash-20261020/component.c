/* SPDX-License-Identifier: GPL-2.0-only */
#include "fixture.h"
extern void sha256_init(struct sha256_ctx *);
extern void sha224_init(struct sha224_ctx *);
extern void sha256_blocks_generic(struct sha256_block_state *,const u8 *,unsigned long);
#ifndef RT_SHA_VARIANT
#define RT_SHA_VARIANT 1
#endif
struct rt_sha_state rt_sha_owned;
#ifdef RT_SHA_EXTENSION
#define APPLY_SECTION __attribute__((section("freplace/rt_sha_apply"),used))
#else
#define APPLY_SECTION
#endif
/* A complete one-block SHA-224/256 application request: the input is an
 * already padded 55-byte message in owned storage.  This does not truncate
 * or bound the source compressor's general loop; its block argument is one. */
APPLY_SECTION __attribute__((noinline))
unsigned rt_sha_apply(unsigned algorithm)
{
 if(algorithm) {
  sha224_init(&rt_sha_owned.sha224);
  sha256_blocks_generic(&rt_sha_owned.sha224.ctx.state,rt_sha_owned.sha224.ctx.buf,1);
 } else {
  sha256_init(&rt_sha_owned.sha256);
  sha256_blocks_generic(&rt_sha_owned.sha256.ctx.state,rt_sha_owned.sha256.ctx.buf,1);
 }
 ++rt_sha_owned.calls;rt_sha_owned.last=algorithm;
 return RT_SHA_VARIANT;
}
char rt_sha_license[] __attribute__((section("license"),used))="GPL";
