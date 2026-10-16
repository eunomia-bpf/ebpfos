// SPDX-License-Identifier: GPL-2.0-only
#pragma once
namespace legacy_product {
using Word=unsigned long long;
struct Pair {Word high,low;};
inline __attribute__((always_inline)) Pair multiply(Word a,Word b) {
 constexpr Word mask=0xffffffffULL;
 Word a0=a&mask,a1=a>>32,b0=b&mask,b1=b>>32;
 Word p00=a0*b0,p01=a0*b1,p10=a1*b0,p11=a1*b1;
 Word middle=(p00>>32)+(p01&mask)+(p10&mask);
 return {p11+(p01>>32)+(p10>>32)+(middle>>32),(p00&mask)|(middle<<32)};
}
}
