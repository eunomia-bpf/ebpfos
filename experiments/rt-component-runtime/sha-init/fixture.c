/* SPDX-License-Identifier: GPL-2.0-only */
/* Test entry and private objects; the two Linux bodies are linked unchanged. */
#include "fixture.h"
extern void sha256_init(struct sha256_ctx *);
extern void sha224_init(struct sha224_ctx *);
struct rt_sha_state rt_sha_owned;
__attribute__((section("syscall"),used))
int rt_sha_entry(const struct rt_sha_request *request)
{
 if (request->algorithm > 1) return -22;
 /* Source initialization must preserve each context's untouched buffer. */
 for (unsigned i=0;i<64;++i) {
  rt_sha_owned.sha256.ctx.buf[i]=(u8)(request->seed+i);
  rt_sha_owned.sha224.ctx.buf[i]=(u8)(request->seed-i);
 }
 if (request->algorithm) sha224_init(&rt_sha_owned.sha224);
 else sha256_init(&rt_sha_owned.sha256);
 ++rt_sha_owned.calls;
 rt_sha_owned.last=request->algorithm;
 return 0;
}
char rt_sha_license[] __attribute__((section("license"),used))="GPL";
