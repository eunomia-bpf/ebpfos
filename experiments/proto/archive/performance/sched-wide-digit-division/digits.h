// SPDX-License-Identifier: GPL-2.0-only
#pragma once
namespace digit_division {
using Word=unsigned long long;
struct Result { Word quotient,remainder; };
static constexpr Word Base=Word(1)<<32,Mask=Base-1;
// n = high*Base + digit, v = v1*Base + v0. The divisor's
// leading digit is >= Base/2 and high < v. The leading-digit estimate
// is at most two too large. Short-circuiting keeps products in one word.
__attribute__((always_inline)) inline Word quotientDigit(Word high,Word digit,Word v1,Word v0) {
 Word q=high/v1,r=high-q*v1;
 if(q>=Base || q*v0>(r<<32)+digit) {
  --q;r+=v1;
  if(r<Base && (q>=Base || q*v0>(r<<32)+digit))--q;
 }
 return q;
}
__attribute__((always_inline)) inline void normalizeStep(Word &v,unsigned &shift,unsigned bits) {
 if(v<(Word(1)<<(64-bits))) {v<<=bits;shift+=bits;}
}
// Defined domain: divisor != 0 and high < divisor, exactly the domain
// in which x86's unsigned 128-by-64 DIV has a representable quotient.
// All operations below are unsigned words; wraps in the reconstruction
// subtractions deliberately discard equal high digits.
__attribute__((always_inline)) inline Result divide(Word high,Word low,Word divisor) {
 if(!high) {Word q=low/divisor;return {q,low-q*divisor};}
 if(divisor<Base) {
  Word n1=(high<<32)|(low>>32),q1=n1/divisor,r1=n1-q1*divisor;
  Word n0=(r1<<32)|(low&Mask),q0=n0/divisor;
  return {(q1<<32)|q0,n0-q0*divisor};
 }
 Word v=divisor;unsigned shift=0;
 normalizeStep(v,shift,16);normalizeStep(v,shift,8);
 normalizeStep(v,shift,4);normalizeStep(v,shift,2);normalizeStep(v,shift,1);
 // Mask the shift count so even the unselected expression is defined.
 Word carry=shift ? low>>((64-shift)&63):0;
 Word upper=(high<<shift)|carry,lower=low<<shift;
 Word v1=v>>32,v0=v&Mask,d1=lower>>32,d0=lower&Mask;
 Word q1=quotientDigit(upper,d1,v1,v0);
 Word middle=(upper<<32)+d1-q1*v;
 Word q0=quotientDigit(middle,d0,v1,v0);
 return {(q1<<32)|q0,((middle<<32)+d0-q0*v)>>shift};
}
} // namespace digit_division
