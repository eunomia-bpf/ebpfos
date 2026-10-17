// SPDX-License-Identifier: GPL-2.0-only
#include "arithmetic.h"
#include <cstdio>
using product_words::Word;
int main(){Word seed=0x85bbaa24dabf0011ULL;auto next=[&](){seed^=seed<<13;seed^=seed>>7;seed^=seed<<17;return seed;};Word checksum=0;
 for(unsigned i=0;i<1000000;++i){Word a=next(),b=next(),lo,hi;if(i%7==0)a=~Word(0);if(i%11==0)b=~Word(0);asm("mulq %[b]":"=a"(lo),"=d"(hi):"a"(a),[b]"r"(b):"cc");auto p=product_words::multiply(a,b);if(lo!=p.low||hi!=p.high)return 1;checksum+=lo^hi;}
 puts("cases,mismatches");puts("1000000,0");return 0;}
