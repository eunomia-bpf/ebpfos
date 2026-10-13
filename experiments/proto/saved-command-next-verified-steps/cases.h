// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <vector>
#include <algorithm>
#include <cstdlib>
#include <cstring>
#include "fixture.h"
struct Plan {unsigned id,kind,length,start;U64 position,count;bool nullSeq;std::vector<unsigned> values;};
inline U64 expected(const Plan &p){
 unsigned first=p.start+(p.position!=0 || p.count!=0);
 for(unsigned i=first;i<p.length;i++)if(p.values[i]!=~0u)return ADDRESS_BASE+TABLE_OFFSET+4*i;
 return 0;
}
inline std::vector<Plan> plans(){
 std::vector<Plan> out;
 auto add=[&](unsigned kind,unsigned n,unsigned start,U64 pos,U64 count,bool nullSeq,int hit,unsigned value,bool duplicate=false){
  Plan p={unsigned(out.size()),kind,n,start,pos,count,nullSeq,std::vector<unsigned>(n,~0u)};
  if(hit>=0)p.values[unsigned(hit)]=value;
  if(duplicate && n)p.values.back()=value;
  out.push_back(std::move(p));
 };
 for(unsigned n:{0u,1u,7u,17u,65u,257u,1025u})for(unsigned start:{0u,n/2,n,n+1})for(U64 pos:{0ULL,1ULL,15ULL,~0ULL,1ULL<<63,(1ULL<<63)-1})for(U64 count:{0ULL,1ULL,~0ULL,1ULL<<63}){
  std::vector<int> hits={-1};if(n)hits={-1,0,int(n/2),int(n)-1};
  for(int hit:hits)add(0,n,start,pos,count,false,hit,0x12345678u);
 }
 for(unsigned n:{1u,17u,1025u})for(U64 pos:{1ULL,15ULL,~0ULL,1ULL<<63,(1ULL<<63)-1})add(1,n,0,pos,0,true,n>1?int(n)-1:-1,1);
 for(unsigned n:{17u,65u,257u,1025u})for(unsigned value:{0u,1u,0x80000000u,0xfffffffeu}){
  add(2,n,0,0,0,false,0,value,true);
  add(3,n,0,0,1,false,0,value,true);
 }
 return out;
}
inline void put(Store &s,unsigned off,U64 value,unsigned bytes=8){memcpy(s.input+off,&value,bytes);}
inline U64 get(const Store &s,unsigned off,unsigned bytes=8){U64 v=0;memcpy(&v,s.input+off,bytes);return v;}
inline void initialize(Store &s,const Plan &p,U64 base){
 s={};s.frame[5]=RESULT_SENTINEL;s.frame[0]=p.nullSeq?0:base+SEQ_OFFSET;s.frame[1]=base+TABLE_OFFSET+4*p.start;s.frame[2]=base+POS_OFFSET;
 if(p.length>MAX_SLOTS || p.values.size()!=p.length || p.start>p.length+1)std::abort();
 put(s,GLOBAL_OFFSET,base+SAVED_OFFSET);put(s,POS_OFFSET,p.position);put(s,SEQ_OFFSET+24,p.count);
 put(s,SAVED_OFFSET+131080,base+TABLE_OFFSET);put(s,SAVED_OFFSET+131088,p.length,4);
 for(unsigned i=0;i<MAX_SLOTS+2;i++)put(s,TABLE_OFFSET+4*i,i<p.length?p.values[i]:0xfedcba98u,4);
}
