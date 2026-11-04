// SPDX-License-Identifier: GPL-2.0-only
#include "api.h"
#ifndef WK_VARIANT
#define WK_VARIANT 1
#endif
#ifndef WK_BATCHED
#define WK_BATCHED 0
#endif
extern "C" {
struct wk_sha_owner wk_sha_owned;
#ifdef WK_EXTENSION
__attribute__((section("freplace/rt_sha_apply"),used))
#endif
__attribute__((noinline)) unsigned rt_sha_apply(unsigned command) {
 if(command>>17)return 0;
 unsigned blocks=command&255,slot=(command>>8)&15;
 if(blocks>128)return 0;
 if(command&4096) {
  if(blocks)return 0;
  wk_sha_owned.contexts[(command>>13)&15]=wk_sha_owned.contexts[slot];
 }else if(!blocks)sha256_init(&wk_sha_owned.contexts[slot]);
 else {
#if !WK_BATCHED
  for(unsigned i=0;i<blocks;++i)
   sha256_blocks_generic(&wk_sha_owned.contexts[slot].ctx.state,wk_sha_owned.input+i*64,1);
#else
  sha256_blocks_generic(&wk_sha_owned.contexts[slot].ctx.state,wk_sha_owned.input,blocks);
#endif
 }
 ++wk_sha_owned.calls;wk_sha_owned.last=command;return WK_VARIANT;
}
char wk_sha_license[] __attribute__((section("license"),used))="GPL";
}
