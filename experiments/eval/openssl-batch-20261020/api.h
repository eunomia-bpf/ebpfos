/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef WK_OPENSSL_BATCH_API_H
#define WK_OPENSSL_BATCH_API_H
typedef unsigned int u32;
typedef unsigned char u8;
struct sha256_block_state {u32 h[8];};
struct __sha256_ctx {struct sha256_block_state state;unsigned long long bytecount;u8 buf[64] __attribute__((aligned(8)));};
struct sha256_ctx {struct __sha256_ctx ctx;};
struct wk_sha_owner {
 struct sha256_ctx contexts[16];
 u8 input[8192];
 u32 calls,last;
};
struct wk_sha_request {u32 command,result;};
#ifdef __cplusplus
extern "C" {
#endif
extern struct wk_sha_owner wk_sha_owned;
unsigned rt_sha_apply(unsigned);
int wk_sha_entry(struct wk_sha_request *);
void sha256_init(struct sha256_ctx *);
void sha256_blocks_generic(struct sha256_block_state *,const u8 *,unsigned long);
#ifdef __cplusplus
}
#endif
#endif
