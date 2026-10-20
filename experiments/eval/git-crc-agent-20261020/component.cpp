// SPDX-License-Identifier: GPL-2.0-only
#include "api.h"
#ifndef WK_VARIANT
#define WK_VARIANT 1
#endif
extern "C" {
wk_crc_owner wk_crc_owned;
#ifdef WK_EXTENSION
__attribute__((section("freplace/rt_crc_apply"),used))
#endif
__attribute__((noinline)) u32 rt_crc_apply(u32 length){
 if(length>sizeof(wk_crc_owned.input))return 0;
 wk_crc_owned.crc=crc32_le(wk_crc_owned.crc,wk_crc_owned.input,length);
 ++wk_crc_owned.calls;wk_crc_owned.last=length;return WK_VARIANT;
}
char wk_crc_license[] __attribute__((section("license"),used))="GPL";
}
