// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "fixture.h"
#include <algorithm>
#include <cstdint>
#include <cstring>
#include <vector>
struct Plan {unsigned id,blocks,pattern,mode,seed;};
inline std::vector<Plan> plans() {
 std::vector<Plan> out;auto add=[&](unsigned n,unsigned pattern,unsigned mode,unsigned seed){out.push_back({unsigned(out.size()),n,pattern,mode,seed});};
 for(unsigned n:{0u,1u,2u,3u,4u,8u,16u,31u,64u,128u,256u,512u})for(unsigned pattern=0;pattern<10;pattern++)for(unsigned mode=0;mode<3;mode++)add(n,pattern,mode,17+n*13+pattern);
 for(unsigned seed=1;seed<=40;seed++)for(unsigned mode=0;mode<3;mode++)add(1+seed%31,9,mode,seed*731);
 return out;
}
inline unsigned alignment(unsigned start){return start?unsigned(__builtin_ctz(start)):64;}
struct Region {unsigned start=0,size=0;};
inline Region largest(const std::vector<unsigned char> &free) {
 Region best;for(unsigned i=0;i<free.size();) {if(!free[i]){i++;continue;}unsigned start=i;while(i<free.size() && free[i])i++;unsigned n=i-start;if(n>best.size || (n==best.size && alignment(start)>alignment(best.start)))best={start,n};}return best;
}
inline std::vector<unsigned char> initialize(Store &s,const Plan &p) {
 s={};std::fill(s.input,s.input+INPUT_WORDS,0x5a5aa5a5);std::vector<unsigned char> free(p.blocks*1024,0);unsigned state=p.seed;
 auto random=[&](){state^=state<<13;state^=state>>17;state^=state<<5;return state;};
 for(unsigned b=0;b<p.blocks;b++) {
  auto range=[&](unsigned a,unsigned z){for(unsigned i=a;i<z;i++)free[b*1024+i]=1;};
  switch(p.pattern) {
   case 0:break;case 1:range(0,1024);break;case 2:if(!(b&1))range(0,1024);break;
   case 3:range(1,33);break;case 4:range(64,128);break;case 5:range(0,33);range(991,1024);break;
   case 6:if(b%3==1)range(0,1024);else{range(0,127);range(897,1024);}break;
   case 7:range(8,24);range(64,80);break;
   case 8:range(b==0?17:0,b+1==p.blocks?991:1024);break;
   case 9:for(unsigned j=0;j<6;j++){unsigned a=random()%1024,z=std::min(1024u,a+1+random()%400);range(a,z);}break;
  }
  std::vector<unsigned char> local(free.begin()+b*1024,free.begin()+(b+1)*1024);auto best=largest(local);unsigned first=0,left=0,right=0;while(first<1024 && !local[first])first++;while(left<1024 && local[left])left++;while(right<1024 && local[1023-right])right++;
  U32 fields[8]={0,0,best.size,best.start,left,right,first,1024};memcpy((char *)s.input+BLOCKS_OFFSET+b*32,fields,32);
 }
 unsigned first=0,left=0,right=0;while(first<free.size() && !free[first])first++;while(left<free.size() && free[left])left++;while(right<free.size() && free[free.size()-1-right])right++;
 unsigned scan=0;if(p.mode==2){while(first+scan<free.size() && free[first+scan])scan++;}
 U32 fields[8]={scan,first,0,0,left,right,first,unsigned(free.size())};memcpy((char *)s.input+MD_OFFSET,fields,32);
 U64 pointer=ADDRESS_BASE+BLOCKS_OFFSET;memcpy((char *)s.input+PTR_OFFSET,&pointer,8);s.input[PAGES_OFFSET/4]=p.blocks;s.frame[2]=p.mode==1;
 return free;
}
