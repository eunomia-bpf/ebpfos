// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "fixture.h"
#include <vector>
#include <algorithm>
#include <cstring>
#include <cstdlib>
#include <functional>
#include <set>
struct Plan {unsigned id,count,shape,target,hit,odd,retries,mode;long long bias;};
static inline std::vector<Plan> plans() {
 std::vector<Plan> out;
 auto add=[&](unsigned count,unsigned shape,unsigned target,unsigned hit,unsigned odd,unsigned retries,unsigned mode,long long bias){out.push_back({(unsigned)out.size(),count,shape,target,hit,odd,retries,mode,bias});};
 for(unsigned count:{0u,1u,3u,15u,63u,127u})for(unsigned shape:{0u,1u,2u})for(unsigned target:std::set<unsigned>{0u,count/2,count?count-1:0})for(unsigned hit:{0u,1u})for(long long bias:{-1000LL,0LL,1000LL})add(count,shape,target,hit,0,0,0,bias);
 for(unsigned shape:{0u,1u,2u})for(unsigned odd:{0u,1u,2u,7u,65u})for(unsigned retries:{0u,1u,3u,17u})for(unsigned mode:{0u,1u,2u}) {
  // Keep long schedules on modest trees; long static trees are tested above.
  add(15,shape,14,mode==2,odd,retries,mode,-1000);
 }
 return out;
}
static inline unsigned inode_rank(unsigned index){return index/16;}
static inline long long key(const Plan &p,unsigned index,unsigned forest) {
 long long value=p.bias+2*(index%16);
 if(p.mode==1 && forest==1 && index==p.target)value++;
 return value;
}
static inline unsigned initialize(Store &s,const Plan &p,U64 base) {
 s={};if(p.count>127)std::abort();
 U64 query=base+INODE_OFFSET+8*inode_rank(p.target);
 s.frame[0]=query;s.frame[1]=(U64)(p.bias+2*(p.target%16)+(p.hit?0:1));s.frame[5]=RESULT_SENTINEL;
 auto address=[&](unsigned forest,unsigned index){return base+NODE_OFFSET+NODE_STRIDE*(forest*p.count+index);};
 auto word=[&](unsigned forest,unsigned index,unsigned offset)->U64 &{return s.input[(NODE_OFFSET+NODE_STRIDE*(forest*p.count+index)+offset)/8];};
 U64 roots[2]={};
 for(unsigned f=0;f<2;f++) {
  for(unsigned i=0;i<p.count;i++) {word(f,i,NODE_INODE)=base+INODE_OFFSET+8*inode_rank(i);word(f,i,NODE_KEY)=(U64)key(p,i,f);}
  if(!p.count)continue;
  if(p.shape==0) {
   std::function<U64(unsigned,unsigned)> build=[&](unsigned lo,unsigned hi)->U64 {
    if(lo==hi)return 0;unsigned mid=lo+(hi-lo)/2;
    word(f,mid,16)=build(lo,mid);word(f,mid,8)=build(mid+1,hi);return address(f,mid);
   };roots[f]=build(0,p.count);
  }else if(p.shape==1){roots[f]=address(f,0);for(unsigned i=0;i+1<p.count;i++)word(f,i,8)=address(f,i+1);}
  else {roots[f]=address(f,p.count-1);for(unsigned i=1;i<p.count;i++)word(f,i,16)=address(f,i-1);}
 }
 s.input[ROOT_OFFSET/8]=roots[0];put_sequence(&s,0xfffffffc);
 s.control[0]=roots[0];s.control[1]=roots[1];s.control[2]=0xfffffffc;s.control[3]=p.odd;s.control[4]=p.retries;s.control[5]=p.mode;
 return p.count;
}
static inline U64 model(const Plan &p,unsigned forest) {
 unsigned wanted=inode_rank(p.target);long long offset=p.bias+2*(p.target%16)+(p.hit?0:1);
 // An independent linear key lookup; no tree walk or sequence loop.
 for(unsigned i=0;i<p.count;i++)if(inode_rank(i)==wanted && key(p,i,forest)==offset)return ADDRESS_BASE+NODE_OFFSET+NODE_STRIDE*(forest*p.count+i);
 return 0;
}
static inline U64 normalize(U64 value,U64 base){return value?value-base+ADDRESS_BASE:0;}
static inline void normalize_image(Store &s,const Plan &p,U64 base) {
 s.input[ROOT_OFFSET/8]=normalize(s.input[ROOT_OFFSET/8],base);
 for(unsigned f=0;f<2;f++)for(unsigned i=0;i<p.count;i++)for(unsigned offset:{8u,16u,(unsigned)NODE_INODE}) {
  U64 &v=s.input[(NODE_OFFSET+NODE_STRIDE*(f*p.count+i)+offset)/8];v=normalize(v,base);
 }
 s.control[0]=normalize(s.control[0],base);s.control[1]=normalize(s.control[1],base);
}
