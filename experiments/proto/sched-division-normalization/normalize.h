// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../sched-wide-digit-division/digits.h"
namespace narrow_normalization {
using namespace digit_division;
static_assert(sizeof(unsigned)==4,"32-bit normalization word");
__attribute__((always_inline)) inline void step(unsigned &upper,unsigned &shift,unsigned bits) {
 if(upper<(1U<<(32-bits))){upper<<=bits;shift+=bits;}
}
// Called only after divisor >= 2^32. Its upper word is therefore nonzero.
__attribute__((always_inline)) inline unsigned count(Word divisor) {
 unsigned upper=divisor>>32,shift=0;
 step(upper,shift,16);step(upper,shift,8);step(upper,shift,4);step(upper,shift,2);
 if(upper<(1U<<31))++shift;
 return shift;
}
__attribute__((always_inline)) inline Result divide(Word high,Word low,Word divisor) {
 if(!high){Word q=low/divisor;return {q,low-q*divisor};}
 if(divisor<Base){
  Word n1=(high<<32)|(low>>32),q1=n1/divisor,r1=n1-q1*divisor;
  Word n0=(r1<<32)|(low&Mask),q0=n0/divisor;
  return {(q1<<32)|q0,n0-q0*divisor};
 }
 unsigned shift=count(divisor);Word v=divisor<<shift;
 Word carry=shift?low>>((64-shift)&63):0;
 Word upper=(high<<shift)|carry,lower=low<<shift;
 Word v1=v>>32,v0=v&Mask,d1=lower>>32,d0=lower&Mask;
 Word q1=quotientDigit(upper,d1,v1,v0);
 Word middle=(upper<<32)+d1-q1*v;
 Word q0=quotientDigit(middle,d0,v1,v0);
 return {(q1<<32)|q0,((middle<<32)+d0-q0*v)>>shift};
}
}
