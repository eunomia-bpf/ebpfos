// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <cstdint>
#include <string>
#include <vector>
struct Case {unsigned id;std::string s;int32_t needle;};
inline std::vector<Case> cases() {
 std::vector<Case> out;auto add=[&](std::string s,int32_t needle){out.push_back({unsigned(out.size()),std::move(s),needle});};
 for(unsigned length:{0u,1u,15u,16u,63u,64u,255u,1023u,4095u,8191u}) {
  std::string s(length,'x');for(int needle:{0,int('x'),int('z'),-1,256,INT32_MIN})add(s,needle);
  if(length) {
   for(unsigned pos:{0u,length/2,length-1}){auto t=s;t[pos]='Q';add(t,'Q');add(t,'Q'+256);}
   auto t=s;t[0]='Q';t[length/2]='Q';t[length-1]='Q';add(t,'Q');
  }
 }
 for(unsigned byte=0;byte<256;byte++) {
  std::string s={char(byte),'a',char(byte),'b',char(byte)};
  for(int offset:{-256,0,256})add(s,int(byte)+offset);
 }
 for(unsigned pos:{0u,1u,15u,63u,511u}) {
  std::string s(600,'a');s[0]='Q';s[pos]=0;s[599]='Q';
  for(int needle:{0,int('a'),int('Q'),256,-1})add(s,needle);
 }
 std::string high={'a',char(128),char(255)};for(int needle:{-256,-1,127,128,255,257,511,INT32_MAX})add(high,needle);
 uint64_t seed=0xaef039d875ULL;auto next=[&](){seed^=seed<<13;seed^=seed>>7;seed^=seed<<17;return seed;};
 for(unsigned n=0;n<128;n++) {
  std::string s;unsigned length=next()%256;for(unsigned i=0;i<length;i++)s+=char(next()%256);
  int32_t needle=int32_t(next());if(n%3==0 && length)needle=static_cast<unsigned char>(s[next()%length]);else if(n%3==1)needle=0;add(s,needle);
 }
 return out;
}
inline uint32_t event(uint64_t index,unsigned value){return uint32_t((index<<8)|value);}
struct Expected {int64_t result;std::vector<uint32_t> events;};
inline Expected reference(const Case &c) {
 Expected out={-1,{}};unsigned needle=uint32_t(c.needle)&255;
 for(uint64_t i=0;;i++) {
  unsigned value=static_cast<unsigned char>(c.s.c_str()[i]);out.events.push_back(event(i,value));if(value==needle)out.result=int64_t(i);if(!value)return out;
 }
}
