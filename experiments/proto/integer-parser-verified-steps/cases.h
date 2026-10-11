// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <cstdint>
#include <string>
#include <vector>
struct Case { unsigned id,base; uint64_t limit; std::string input; };
inline std::vector<Case> cases() {
 std::vector<Case> out;
 std::vector<std::string> words={"","0","1","9","a","f","F","10","0777","123abc!","18446744073709551615","18446744073709551616","ffffffffffffffff","10000000000000000",std::string(65,'1'),std::string(1023,'0'),std::string(4095,'0'),"ABCdef0123456789!"};
 for(const auto &s:words)for(unsigned base:{2u,8u,10u,16u})for(uint64_t limit:{uint64_t(0),uint64_t(1),uint64_t(16),UINT64_MAX})out.push_back({unsigned(out.size()),base,limit,s});
 uint64_t seed=0xaef039d875ULL;auto next=[&](){seed^=seed<<13;seed^=seed>>7;seed^=seed<<17;return seed;};
 const char alphabet[]="0123456789ABCDEFabcdef!z";
 for(unsigned n=0;n<256;n++){std::string s;unsigned length=next()%64;for(unsigned j=0;j<length;j++)s.push_back(alphabet[next()%(sizeof(alphabet)-1)]);unsigned base=unsigned(next()%15)+2;uint64_t limit=next()%80;out.push_back({unsigned(out.size()),base,limit,s});}
 return out;
}
inline std::pair<unsigned,uint64_t> reference(const Case &c) {
 uint64_t value=0;unsigned count=0;bool overflow=false;
 for(unsigned char ch:c.input) {
  if(count>=c.limit)break;
  unsigned lower=ch|32,valueDigit;
  if(ch>='0' && ch<='9')valueDigit=ch-'0';else if(lower>='a' && lower<='f')valueDigit=lower-'a'+10;else break;
  if(valueDigit>=c.base)break;
  __uint128_t full=__uint128_t(value)*c.base+valueDigit;overflow|=full>UINT64_MAX;value=uint64_t(full);count++;
 }
 return {count|(overflow?0x80000000u:0),value};
}
