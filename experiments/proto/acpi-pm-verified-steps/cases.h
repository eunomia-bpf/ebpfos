// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "fixture.h"
#include <array>
#include <algorithm>
#include <vector>
#include <cstring>
struct Plan {unsigned id,port;std::vector<unsigned> samples;};
inline unsigned high(unsigned value,unsigned pattern,unsigned position){return value|(pattern==1?0xa5000000u:pattern==2?((position*73u+128u)&255u)<<24:0);}
inline std::vector<Plan> plans(unsigned first) {
 std::vector<Plan> out;auto add=[&](unsigned port,std::vector<unsigned> v){out.push_back({first+unsigned(out.size()),port,std::move(v)});};
 for(unsigned scale:{1u,0x7fffffu})for(unsigned a=0;a<3;a++)for(unsigned b=0;b<3;b++)for(unsigned c=0;c<3;c++)for(unsigned h=0;h<3;h++)for(unsigned port:{0x608u,0xabcd0608u,0xffff0608u}) {
  auto level=[&](unsigned n){return scale==1?n:n==0?0u:n==1?0x7fffffu:MASK;};
  unsigned x=level(a),y=level(b),z=level(c);std::vector<unsigned> v={high(x,h,0),high(y,h,1),high(z,h,2)};
  if(retry(x,y,z)){v.push_back(high(MASK,h,3));v.push_back(high(0,h,4));v.push_back(high(1,h,5));}add(port,std::move(v));
 }
 std::array<std::array<unsigned,3>,3> bad={{{2,1,3},{3,2,1},{1,3,2}}},good={{{1,2,3},{MASK-1,MASK,0},{MASK,0,1}}};
 for(unsigned repeats:{0u,1u,2u,15u,16u,17u,255u,256u,257u,1024u})for(auto b:bad)for(auto g:good)for(unsigned h:{0u,2u})for(unsigned port:{0x608u,0xabcd0608u}) {
  std::vector<unsigned> v;for(unsigned i=0;i<repeats;i++)for(auto n:b)v.push_back(high(n,h,v.size()));for(auto n:g)v.push_back(high(n,h,v.size()));add(port,std::move(v));
 }
 return out;
}
inline void initialize(Store &s,unsigned port,const std::vector<unsigned> &samples) {s={};s.port_word=port;s.frame[5]=0xdeadbeef;s.control[0]=samples.size();if(samples.size()>SAMPLES)__builtin_trap();std::copy(samples.begin(),samples.end(),s.samples);}
inline std::pair<unsigned,unsigned> expected(const std::vector<unsigned> &samples) {
 for(unsigned n=0;n+2<samples.size();n+=3)if(!retry(samples[n],samples[n+1],samples[n+2]))return {samples[n+1]&MASK,n+3};__builtin_trap();
}
