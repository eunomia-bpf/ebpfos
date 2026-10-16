// SPDX-License-Identifier: GPL-2.0-only
#include "normalize.h"
#include <cstdio>
#include <cstdint>
#include <cstdlib>
#include <initializer_list>
using digit_division::Word;
static Word seed=0x70e74eb9e818ade1ULL;
static Word randomWord(){seed^=seed<<13;seed^=seed>>7;seed^=seed<<17;return seed;}
static digit_division::Result nativeDivide(Word high,Word low,Word divisor) {
 Word q,r;asm("divq %[d]":"=a"(q),"=d"(r):"a"(low),"d"(high),[d]"r"(divisor):"cc");return {q,r};
}
int main() {
 const Word edge[]={1,2,3,0x7fffffffULL,0x80000000ULL,0xffffffffULL,
  0x100000000ULL,0x100000001ULL,0x7fffffff00000000ULL,0x7fffffffffffffffULL,
  0x8000000000000000ULL,0x8000000000000001ULL,0xffffffff00000001ULL,~Word(0)};
 unsigned counts[3]={};Word checksum=0;
 for(unsigned bit=32;bit<64;++bit)for(Word offset: {Word(0),Word(1)}){Word d=(Word(1)<<bit)+offset;unsigned got=narrow_normalization::count(d),expected=__builtin_clzll(d);if(got!=expected)return 2;}
 for(unsigned i=0;i<1000000;++i) {
  Word d=i%4==0 ? edge[(i/4)%14] : randomWord()|1;
  Word high=i%7==0 ? 0 : i%7==1 ? d-1 : randomWord()%d;
  Word low=i%5==0 ? ~Word(0) : i%5==1 ? 0 : randomWord();
  auto expected=nativeDivide(high,low,d),got=narrow_normalization::divide(high,low,d);
  if(expected.quotient!=got.quotient || expected.remainder!=got.remainder) {
   fprintf(stderr,"mismatch i=%u high=%llx low=%llx d=%llx q=%llx/%llx r=%llx/%llx\n",i,high,low,d,expected.quotient,got.quotient,expected.remainder,got.remainder);return 1;
  }
  ++counts[!high?0:d<digit_division::Base?1:2];checksum+=got.quotient^got.remainder;
 }
 printf("cases,zero_high,small_divisor,normalized,mismatches,checksum\n1000000,%u,%u,%u,0,%llu\n",counts[0],counts[1],counts[2],checksum);
}
