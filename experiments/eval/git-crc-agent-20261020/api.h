/* SPDX-License-Identifier: GPL-2.0-only */
#pragma once
using u32=unsigned int;using u8=unsigned char;
struct wk_crc_owner {u32 crc,calls,last,reserved;u8 input[8192];};
struct wk_crc_request {u32 length,result;};
extern "C" {
extern wk_crc_owner wk_crc_owned;
u32 crc32_le(u32,const void *,unsigned long);
u32 rt_crc_apply(u32);
}
