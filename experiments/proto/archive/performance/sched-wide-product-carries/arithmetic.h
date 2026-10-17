// SPDX-License-Identifier: GPL-2.0-only
#pragma once
namespace product_words {
using Word=unsigned long long;
struct Pair {Word high,low;};
inline __attribute__((always_inline)) Pair multiply(Word a,Word b) {
 constexpr Word mask=0xffffffffULL;
 Word a0=a&mask,a1=a>>32,b0=b&mask,b1=b>>32;
 Word t=a1*b0+((a0*b0)>>32),w=(t&mask)+a0*b1;
 return {a1*b1+(t>>32)+(w>>32),a*b};
}
}
