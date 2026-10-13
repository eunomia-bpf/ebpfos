// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <vector>
#include <algorithm>
#include <cstdlib>
#include <cstring>
#include "fixture.h"
struct Plan {unsigned id,kind,groups,count,length,requested,actual,gate;int match;bool nullOutput,prefix,duplicate;};
inline std::vector<Plan> plans(){
 std::vector<Plan> out;
 auto add=[&](unsigned kind,unsigned groups,unsigned count,unsigned length,unsigned requested,unsigned actual,int match,bool no=false,bool prefix=false,bool duplicate=false,unsigned gate=0){out.push_back({unsigned(out.size()),kind,groups,count,length,requested,actual,gate,match,no,prefix,duplicate});};
 for(unsigned g:{0u,1u,3u})for(unsigned n:{0u,1u,7u,17u}){
  unsigned total=g*n;std::vector<int> hits={-1};if(total)hits={-1,0,int(total/2),int(total)-1};
  for(unsigned length:{0u,7u})for(unsigned wanted:{0u,1u,2u,4u,255u})for(unsigned actual:{1u,2u})for(bool no:{false,true})for(int hit:hits)add(0,g,n,length,wanted,actual,hit,no);
 }
 for(unsigned g:{1u,2u})for(unsigned length:{31u,63u})for(unsigned wanted:{0u,1u,2u})for(int hit:{-1,int(g*17/2),int(g*17)-1})add(1,g,17,length,wanted,1,hit,false,true);
 for(unsigned wanted:{0u,1u,2u})for(bool no:{false,true})for(int hit:{-1,0,32,64})add(2,1,65,7,wanted,1,hit,no);
 // First equal name controls type failure even if a later equal name has wanted type.
 for(unsigned wanted:{0u,1u,2u})for(unsigned actual:{1u,2u})for(bool no:{false,true})add(3,3,7,7,wanted,actual,7,no,false,true);
 for(unsigned gate:{1u,2u,3u})for(bool no:{false,true})add(4,1,7,7,1,1,0,no,false,false,gate);
 return out;
}
inline void put(Store &s,unsigned off,U64 value,unsigned width=8){memcpy(s.input+off,&value,width);}
inline U64 get(const Store &s,unsigned off){U64 v;memcpy(&v,s.input+off,8);return v;}
inline U64 expected(const Plan &p){
 if(p.gate || !p.groups || p.match<0)return U64(-22LL);
 if(p.requested && p.requested!=p.actual)return U64(-71LL);
 return 0;
}
inline U64 expectedOutput(const Plan &p,U64 base){return expected(p)==0 && !p.nullOutput?base+PAIR_OFFSET+48*unsigned(p.match)+24:OUTPUT_SENTINEL;}
inline void initialize(Store &s,const Plan &p,U64 base){
 if(p.groups>MAX_GROUPS || p.count>MAX_PER_GROUP || p.length>=NAME_STRIDE)std::abort();
 s={};memset(s.input,0xa7,INPUT_BYTES);s.frame[5]=RESULT_SENTINEL;put(s,POS_OFFSET,OUTPUT_SENTINEL);
 s.frame[0]=p.gate==1?0:base+DATA_OFFSET;s.frame[1]=p.gate==2?0:base+QUERY_OFFSET;s.frame[2]=p.requested;s.frame[3]=p.nullOutput?0:base+POS_OFFSET;
 auto group=[&](unsigned i){return base+GROUP_OFFSET+GROUP_STRIDE*i;};U64 head=base+DATA_OFFSET+8;
 put(s,DATA_OFFSET,p.gate==3?0:base+PACKAGE_OFFSET);put(s,DATA_OFFSET+8,p.groups?group(0):head);put(s,DATA_OFFSET+16,p.groups?group(p.groups-1):head);
 for(unsigned i=0;i<p.length;i++)s.input[QUERY_OFFSET+i]=(unsigned char)('a'+i%23);s.input[QUERY_OFFSET+p.length]=0;
 for(unsigned g=0;g<p.groups;g++){
  unsigned off=GROUP_OFFSET+GROUP_STRIDE*g,package=PACKAGE_OFFSET+24*g;
  put(s,off,g+1<p.groups?group(g+1):head);put(s,off+8,g?group(g-1):head);put(s,off+24,base+package);
  put(s,package,4,4);put(s,package+4,p.count,4);put(s,package+8,base+ELEMENT_OFFSET+24*MAX_PER_GROUP*g);
  for(unsigned i=0;i<p.count;i++){
   unsigned flat=g*p.count+i,element=ELEMENT_OFFSET+24*(MAX_PER_GROUP*g+i),pair=PAIR_OFFSET+48*flat,name=NAME_OFFSET+NAME_STRIDE*flat;
   put(s,element,4,4);put(s,element+4,2,4);put(s,element+8,base+pair);put(s,pair,2,4);put(s,pair+4,p.length,4);put(s,pair+8,base+name);
   memcpy(s.input+name,s.input+QUERY_OFFSET,p.length+1);
   bool equal=int(flat)==p.match || (p.duplicate && flat+1==p.groups*p.count);
   if(!equal){if(!p.length){s.input[name]='x';s.input[name+1]=0;}else s.input[name+(p.prefix?p.length-1:0)]^=0x80;}
   unsigned actual=p.duplicate && flat+1==p.groups*p.count?p.requested:p.actual;put(s,pair+24,actual,4);put(s,pair+32,0x8877665544332211ULL^flat);
  }
 }
}
