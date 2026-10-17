// SPDX-License-Identifier: GPL-2.0-only
// Execute both native LLVM forms against an independent per-bit oracle.
#include <cstdint>
#include <cstdio>
extern "C" uint32_t native_bitmap_inline(uint32_t,const uint64_t *);
extern "C" uint32_t native_bitmap_outlined(uint32_t,const uint64_t *);
static uint64_t next(uint64_t &s) {
 s^=s<<13;s^=s>>7;s^=s<<17;return s;
}
int main() {
 unsigned bad=0,wrong_tail=0;
 std::puts("case_id,bits,pattern,source,outlined,oracle,unmasked_tail,bad");
 for(unsigned i=0;i<8192;i++) {
  uint64_t bitmap[65],seed=0x9e3779b97f4a7c15ULL^(uint64_t(i+1)*0x100000001b3ULL);
  unsigned bits=i<4097?i:(i*977u)%4097,pattern=i%16;
  for(unsigned j=0;j<65;j++) {
   uint64_t r=next(seed);
   bitmap[j]=pattern==0?0:pattern==1?~0ULL:pattern==2?0xaaaaaaaaaaaaaaaaULL:
    pattern==3?0x5555555555555555ULL:pattern==4?1ULL<<((i+j)%64):
    pattern==5?~(1ULL<<((i+j)%64)):r;
  }
  uint64_t tail[]={reinterpret_cast<uintptr_t>(bitmap)};
  unsigned a=native_bitmap_inline(bits,tail),b=native_bitmap_outlined(bits,tail),oracle=0,wrong=0;
  for(unsigned bit=0;bit<bits;bit++)oracle+=(bitmap[bit/64]>>(bit%64))&1;
  for(unsigned bit=0;bit<((bits+63)/64)*64;bit++)wrong+=(bitmap[bit/64]>>(bit%64))&1;
  unsigned mismatch=a!=oracle || b!=oracle;bad+=mismatch;wrong_tail+=wrong!=oracle;
  std::printf("%u,%u,%u,%u,%u,%u,%u,%u\n",i,bits,pattern,a,b,oracle,wrong,mismatch);
 }
 std::fprintf(stderr,"cases=8192 bad=%u unmasked_tail_wrong=%u\n",bad,wrong_tail);
 return bad?1:0;
}
