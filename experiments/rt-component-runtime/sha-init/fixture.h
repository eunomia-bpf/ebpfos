/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_SHA_INIT_FIXTURE_H
#define RT_SHA_INIT_FIXTURE_H
typedef unsigned int u32;
typedef unsigned char u8;
struct sha256_block_state { u32 h[8]; };
struct __sha256_ctx {
 struct sha256_block_state state;
 unsigned long long bytecount;
 u8 buf[64] __attribute__((aligned(8)));
};
struct sha256_ctx { struct __sha256_ctx ctx; };
struct sha224_ctx { struct __sha256_ctx ctx; };
struct rt_sha_request { unsigned int algorithm, seed; };
struct rt_sha_state {
 struct sha256_ctx sha256;
 struct sha224_ctx sha224;
 unsigned int calls, last;
};
extern struct rt_sha_state rt_sha_owned;
int rt_sha_entry(const struct rt_sha_request *);
#endif
