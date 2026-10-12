// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <cstdint>
#include <string>
#include <vector>
#include <stdexcept>
struct Case {unsigned id;uint64_t bits,start;std::vector<uint64_t> words;};
inline std::vector<Case> cases() {
 std::vector<Case> out;auto add=[&](uint64_t bits,uint64_t start,std::vector<uint64_t> words){out.push_back({unsigned(out.size()),bits,start,std::move(words)});};
 for(uint64_t bits:{0ULL,1ULL,63ULL,64ULL,65ULL,127ULL,128ULL,129ULL,511ULL,512ULL,513ULL,4095ULL,4096ULL,4097ULL,65535ULL,65536ULL}) {
  unsigned count=unsigned((bits+63)/64);std::vector<uint64_t> zero(count,UINT64_MAX),full(count);
  std::vector<uint64_t> last=zero;if(bits)last[(bits-1)/64]&=~(1ULL<<((bits-1)%64));
  std::vector<uint64_t> outside=zero;if(bits && bits%64)outside.back()&=~(1ULL<<(bits%64));
  for(uint64_t start:{uint64_t(0),uint64_t(1),uint64_t(63),uint64_t(64),uint64_t(65),bits?bits-1:0,bits,bits+1,UINT64_MAX})for(auto words:{zero,full,last,outside})add(bits,start,std::move(words));
 }
 for(unsigned bit=0;bit<128;bit++)for(uint64_t start:{uint64_t(0),uint64_t(bit),uint64_t(bit+1)}) {
  std::vector<uint64_t> words(2,UINT64_MAX);words[bit/64]&=~(1ULL<<(bit%64));add(128,start,words);
 }
 // Huge scalar extents still have a valid mapped first-word answer, or exit
 // before dereferencing because start >= bits. These are not length caps.
 for(uint64_t bits:{uint64_t(1)<<32,uint64_t(1)<<63,UINT64_MAX}) {
  add(bits,0,{~1ULL});add(bits,63,{~(1ULL<<63)});add(bits,bits,{0});add(bits,UINT64_MAX,{0});
 }
 uint64_t seed=0xaef039d875ULL;auto next=[&](){seed^=seed<<13;seed^=seed>>7;seed^=seed<<17;return seed;};
 for(unsigned n=0;n<256;n++){uint64_t bits=1+next()%4096,start=next()%(bits+65);std::vector<uint64_t> words((bits+63)/64);for(auto &word:words)word=(n&1)?next():UINT64_MAX;add(bits,start,std::move(words));}
 return out;
}
struct Expected {uint64_t result;std::vector<uint64_t> reads;};
inline Expected reference(const Case &c) {
 Expected out={c.bits,{}};if(c.start>=c.bits)return out;
 // Record the actual source word schedule; inspect each bit independently.
 uint64_t first=c.start/64,index=first;
 for(;;index++) {
  if(index>=c.words.size())throw std::runtime_error("Invalid fixture backing extent");
  out.reads.push_back(index);uint64_t word=~c.words[index];if(index==first)word&=UINT64_MAX<<(c.start%64);
  if(word){for(unsigned bit=0;bit<64;bit++)if((word>>bit)&1){uint64_t found=index*64+bit;out.result=found<c.bits?found:c.bits;return out;}}
  if((index+1)*64>=c.bits)return out;
 }
}
inline std::string encodeReads(const std::vector<uint64_t> &reads) {
 std::string out;for(auto index:reads){if(!out.empty())out+=';';out+=std::to_string(index);}return out;
}
