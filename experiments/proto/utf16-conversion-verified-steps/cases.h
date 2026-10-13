// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <vector>
#include <algorithm>
#include <cstdlib>
#include <cstring>
#include "fixture.h"
extern "C" const unsigned char probe_utf8_table_native[TABLE_BYTES];
struct Plan {unsigned id,kind,endian;int inlen,maxout;bool nullInput=false,nullOutput=false;std::vector<unsigned> units;};
inline std::vector<unsigned char> expected(const Plan &p){
 std::vector<unsigned char> out;int remaining=p.inlen,available=p.maxout;unsigned index=0;
 while(remaining>0 && available>0){
  unsigned u=index<p.units.size()?p.units[index]:0;if(!u)break;index++;remaining--;
  if(u>=0xd800 && u<=0xdfff){
   if(u>=0xdc00)continue;if(remaining<=0)break;
   unsigned v=index<p.units.size()?p.units[index]:0;if(v<0xdc00 || v>0xdfff)continue;
   u=0x10000+((u-0xd800)<<10)+(v-0xdc00);index++;remaining--;
  }
  unsigned bytes=u<0x80?1:u<0x800?2:u<0x10000?3:4;if(int(bytes)>available)break;
  if(bytes==1)out.push_back(u);
  else{unsigned shift=6*(bytes-1);out.push_back((bytes==2?0xc0:bytes==3?0xe0:0xf0)|(u>>shift));while(shift){shift-=6;out.push_back(0x80|((u>>shift)&63));}}
  available-=bytes;
 }
 return out;
}
inline std::vector<Plan> plans(){
 std::vector<Plan> out;
 auto add=[&](unsigned kind,unsigned endian,int inlen,int maxout,std::vector<unsigned> units,bool ni=false,bool no=false){out.push_back({unsigned(out.size()),kind,endian,inlen,maxout,ni,no,units});};
 std::vector<std::vector<unsigned>> shortInputs={{1,0x7f},{0x80,0x7ff},{0x800,0xd7ff,0xe000,0xffff},{0xd800,0xdc00},{0xdbff,0xdfff},{0xdc00,0xdfff,65},{0xd800,65,0x800},{0xd800,0xd800,0xdc00},{0xd800},{65,0,0x800},{0xdc00,0xd800,65,0xdc00},{65,0x80,0x800,0xd800,0xdc00,66},{0,65}};
 for(const auto &u:shortInputs)for(unsigned endian:{0u,1u,2u,7u})for(int capacity:{0,1,2,3,4,5})for(int count:{int(u.size()),int(u.size())-1,2147483647})add(0,endian,count,capacity,u);
 for(const auto &u:shortInputs)for(unsigned endian:{0u,1u,2u,7u})for(int capacity:{-1,(-2147483647-1)})for(int count:{int(u.size()),2147483647})add(1,endian,count,capacity,u);
 for(unsigned endian:{0u,1u,2u,7u})for(unsigned guard=0;guard<4;guard++)for(bool ni:{false,true})for(bool no:{false,true})add(2,endian,guard<2?(guard?(-2147483647-1):0):1,guard<2?2147483647:guard==2?0:(-2147483647-1),{65},ni,no);
 std::vector<std::vector<unsigned>> patterns={{65},{0x80},{0x800},{0xd800,0xdc00},{65,0x80,0x800,0xdbff,0xdfff},{0xdc00,0xd800,65}};
 for(unsigned n:{7u,17u,65u,257u})for(const auto &pattern:patterns){
  std::vector<unsigned> units;for(unsigned i=0;i<n;i++)units.push_back(pattern[i%pattern.size()]);
  for(unsigned endian:{0u,1u,2u,7u})for(int capacity:{4,16,int(3*n),2147483647})for(int count:{int(n),int(n)-1})add(3,endian,count,capacity,units);
 }
 return out;
}
inline void initialize(Store &s,const Plan &p,U64 base){
 s={};s.frame[5]=RESULT_SENTINEL;s.frame[0]=p.nullInput?0:base+INPUT_OFFSET;s.frame[1]=unsigned(p.inlen);s.frame[2]=p.endian;s.frame[3]=p.nullOutput?0:base+OUTPUT_OFFSET;s.control[2]=unsigned(p.maxout);
 if(p.units.size()>MAX_UNITS)std::abort();memcpy(s.input+TABLE_OFFSET,probe_utf8_table_native,TABLE_BYTES);
 memset(s.input+OUTPUT_OFFSET,0xa5,OUTPUT_BYTES);
 for(unsigned i=0;i<p.units.size();i++){unsigned u=p.units[i];s.input[INPUT_OFFSET+2*i]=(p.endian==2)?u>>8:u;s.input[INPUT_OFFSET+2*i+1]=(p.endian==2)?u:u>>8;}
}
