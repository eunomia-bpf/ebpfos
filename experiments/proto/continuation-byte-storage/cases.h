// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <string>
#include <vector>
#include <algorithm>
#include <cstdint>
struct Case {unsigned id;std::string input,accept;bool null_accept;};
inline std::vector<Case> cases() {
 std::vector<Case> out;auto add=[&](std::string input,std::string accept,bool null=false){if(input.size()>=8192 || accept.size()>=8192)__builtin_trap();out.push_back({unsigned(out.size()),std::move(input),std::move(accept),null});};
 std::vector<std::string> small={"","a","b","ab","ba","aaa","bbb","aba","bab","abc","cba","xyz","axbycz","!a!","a,b"," ",",,","Qxy","xyQ","Q"};
 for(auto &input:small)for(auto &accept:small)add(input,accept);
 add("","",true);add(std::string("\0unread",7),"",true);
 for(unsigned n:{1u,2u,15u,16u,63u,64u,255u,1023u,4095u,8191u}) {
  std::string x(n,'x'),a(n,'a');add(x,"Q");add(x,"x");add(x,"");add("Q",a);add("a",a);add("xQ",a);add("xQ",a.substr(0,n-1)+'Q');add("Qx",a.substr(0,n-1)+'Q');
  if(n<8191){add(x+'Q',"Q");add("xQ",a+'Q');add("Qx",a+'Q');}
 }
 for(unsigned n:{1u,2u,15u,16u,63u,64u,255u,1023u}) {
  std::string a(n,'a');add("xxxxQ",a.substr(0,n-1)+'Q');add("xxxxx",a);add("Qxxxx",a.substr(0,n-1)+'Q');
 }
 for(unsigned byte=0;byte<256;byte++) {
  std::string one(1,char(byte));add(one,one);add("Q"+one,one);add(one,"Q"+one);add("Q"+one,"x"+one);add(one,"Q");
 }
 for(unsigned pos:{0u,1u,15u,63u,511u}) {
  std::string input(600,'a'),accept(600,'b');input[pos]=0;accept[pos]=0;add(input,"a");add(input,"b");add("b",accept);add(input,accept);
 }
 uint64_t seed=0x135abcd037ULL;auto next=[&](){seed^=seed<<13;seed^=seed>>7;seed^=seed<<17;return seed;};
 for(unsigned n=0;n<128;n++) {
  std::string input,accept;unsigned length=next()%256;for(unsigned i=0;i<length;i++)input+=char(next()%256);unsigned len=next()%32;for(unsigned i=0;i<len;i++)accept+=char(next()%256);if(n%3==0)accept="";if(n%3==1 && length)accept=input.substr(next()%length,next()%32);add(input,accept);
 }
 return out;
}
inline std::string visible(const std::string &s){return s.substr(0,s.find('\0'));}
inline uint64_t reference(const Case &c) {
 auto input=visible(c.input);if(input.empty())return UINT64_MAX;if(c.null_accept)__builtin_trap();auto accept=visible(c.accept);auto position=input.find_first_of(accept);return position==std::string::npos?UINT64_MAX:position;
}
