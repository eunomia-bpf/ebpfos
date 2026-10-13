// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <vector>
#include <algorithm>
#include <cstdlib>
#include <cstring>
#include "fixture.h"
struct Table {unsigned bits;std::vector<U64> values;U64 count,flags;bool absent=false;};
struct Plan {unsigned id,kind;Table left,right;bool alias=false;};
inline U64 hashKey(U64 value,unsigned bits){return bits?(value*7046029254386353131ULL)>>(64-bits):0;}
inline bool empty(const Table &t){return t.absent || (!t.count && !(t.flags&1));}
inline bool expected(const Plan &p) {
 const auto &a=p.left;const auto &b=p.alias?p.left:p.right;
 if(empty(a))return empty(b);
 if(empty(b))return false;
 if(a.count!=b.count)return false;
 for(auto value:a.values)if(std::find(b.values.begin(),b.values.end(),value)==b.values.end())return false;
 return true;
}
inline std::vector<Plan> plans() {
 std::vector<Plan> out;
 auto add=[&](unsigned kind,Table a,Table b,bool alias=false){out.push_back({unsigned(out.size()),kind,a,b,alias});};
 auto values=[](unsigned n){std::vector<U64> v;for(unsigned i=0;i<n;i++)v.push_back(i==0?0:i==1?~0ULL:i==2?1ULL<<63:0x1234000000000000ULL+71*i);return v;};
 for(unsigned ab:{0u,2u,8u})for(unsigned bb:{0u,3u,8u})for(unsigned n:{0u,1u,7u,31u,63u}) {
  auto v=values(n);Table a={ab,v,n,0},b={bb,v,n,0};std::reverse(b.values.begin(),b.values.end());add(0,a,b);
  if(n) {
   for(unsigned pos:{0u,n/2,n-1}){auto missing=b;missing.values[pos]=0xfedcba9876543210ULL;add(1+(pos==0?0:pos==n-1?2:1),a,missing);}
   auto repeated=a;std::fill(repeated.values.begin(),repeated.values.end(),v[0]);add(4,repeated,b);
   auto one=b;std::fill(one.values.begin(),one.values.end(),v[0]);add(5,a,one);
  }
  auto different=b;different.count=n+1;add(6,a,different);
  add(7,a,a,true);
 }
 // Empty classification depends on NULL, count and the modified bit, before loops.
 for(bool an:{false,true})for(bool bn:{false,true})for(U64 af:{0ULL,1ULL,2ULL,3ULL})for(U64 bf:{0ULL,1ULL,2ULL,3ULL})
  add(8,{8,{},0,af,an},{3,{},0,bf,bn});
 // Equal-count diagnostic hashes with inconsistent counts retain the source answer.
 for(unsigned n:{1u,7u,31u})for(U64 count:{0ULL,1ULL,~0ULL})for(U64 flags:{0ULL,1ULL}) {
  auto v=values(n);add(9,{2,v,count,flags},{8,v,count,flags});
 }
 // Long repeated right-table searches: all values hash to one bucket.
 for(unsigned n:{7u,31u,63u}) {
  std::vector<U64> v;for(U64 candidate=1;v.size()<n;candidate++)if(hashKey(candidate,8)==0)v.push_back(candidate);
  Table a={0,v,n,0},b={8,v,n,0};add(10,a,b);
  std::fill(a.values.begin(),a.values.end(),v[0]);add(11,a,b);
 }
 return out;
}
inline unsigned nodeWord(unsigned table,unsigned i){return NODE_WORD+table*MAX_NODES*4+4*((i*37)%MAX_NODES);}
inline void initialize(Store &s,const Plan &p,U64 base) {
 s={};s.frame[5]=RESULT_SENTINEL;
 for(unsigned t=0;t<2;t++) {
  const auto &a=t?p.right:p.left;
  if(a.bits>8 || a.values.size()>MAX_NODES)std::abort();
  unsigned header=t?RIGHT_WORD:LEFT_WORD,buckets=t?RIGHT_BUCKET_WORD:LEFT_BUCKET_WORD;
  s.frame[t]=a.absent?0:base+8*header;
  s.input[header]=a.bits;s.input[header+1]=base+8*buckets;s.input[header+2]=a.count;s.input[header+3]=a.flags;
  for(unsigned i=0;i<a.values.size();i++) {
   unsigned at=nodeWord(t,i),key=hashKey(a.values[i],a.bits);U64 old=s.input[buckets+key];
   s.input[at]=old;s.input[at+1]=base+8*(buckets+key);s.input[at+2]=a.values[i];s.input[at+3]=0x1122334455667788ULL^i;
   if(old)s.input[(old-base)/8+1]=base+8*at;
   s.input[buckets+key]=base+8*at;
  }
 }
 if(p.alias)s.frame[1]=s.frame[0];
}
