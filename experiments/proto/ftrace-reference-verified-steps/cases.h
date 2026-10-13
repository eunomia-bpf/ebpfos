// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <vector>
#include <algorithm>
#include <cstdlib>
#include <cstring>
#include "fixture.h"
struct Table {unsigned bits;std::vector<U64> values;U64 count,flags;bool absent=false;};
struct Plan {unsigned id,kind;U64 enabled,ip;Table filter,notrace;bool alias=false,gatedNull=false;};
inline U64 hashKey(U64 value,unsigned bits){return bits?(value*7046029254386353131ULL)>>(64-bits):0;}
inline bool empty(const Table &t){return t.absent || (!t.count && !(t.flags&1));}
inline bool expected(const Plan &p){
 if(!(p.enabled&1))return false;
 const auto &a=p.filter;const auto &b=p.alias?p.filter:p.notrace;
 if(empty(a)&&empty(b))return true;
 auto contains=[&](const Table &t){return std::find(t.values.begin(),t.values.end(),p.ip)!=t.values.end();};
 if(!empty(a)&&!contains(a))return false;
 return empty(b)||!contains(b);
}
inline Table table(unsigned bits,unsigned n,U64 ip,int match){
 Table t={bits,{},n,0};U64 key=hashKey(ip,bits);
 for(U64 v=1;t.values.size()<n;v++)if(v!=ip&&hashKey(v,bits)==key)t.values.push_back(v);
 if(match>=0)t.values[unsigned(match)]=ip;return t;
}
inline std::vector<Plan> plans(){
 std::vector<Plan> out;
 auto add=[&](unsigned kind,U64 enabled,U64 ip,Table a,Table b,bool alias=false,bool gatedNull=false){out.push_back({unsigned(out.size()),kind,enabled,ip,a,b,alias,gatedNull});};
 for(unsigned n:{0u,1u,7u,17u,65u,257u})for(unsigned bits:{0u,2u,8u})for(U64 ip:{0ULL,~0ULL,1ULL<<63}){
  std::vector<int> positions={-1};if(n)positions={-1,0,int(n/2),int(n)-1};
  for(U64 enabled:{0ULL,1ULL})for(int a:positions)for(int b:positions)add(0,enabled,ip,table(bits,n,ip,a),table(bits,n,ip,b));
 }
 // Count classifies emptiness but does not bound the chain. Alias changes exclusion.
 for(unsigned n:{7u,65u,257u})for(U64 count:{0ULL,1ULL,~0ULL})for(U64 flags:{0ULL,1ULL,2ULL,3ULL})for(bool ah:{false,true})for(bool bh:{false,true})for(bool alias:{false,true}){
  auto a=table(8,n,0x123456789abcdef0ULL,ah?int(n/2):-1),b=table(2,n,0x123456789abcdef0ULL,bh?int(n)-1:-1);
  a.count=b.count=count;a.flags=b.flags=flags;add(1,3,0x123456789abcdef0ULL,a,b,alias);
 }
 // Empty/NULL tables and a disabled ops with no hash pair are source gate controls.
 for(bool an:{false,true})for(bool bn:{false,true})for(U64 af:{0ULL,1ULL})for(U64 bf:{0ULL,1ULL}){
  auto a=table(8,0,~0ULL,-1),b=table(2,0,~0ULL,-1);a.absent=an;b.absent=bn;a.flags=af;b.flags=bf;add(2,1,~0ULL,a,b);
 }
 for(U64 enabled:{0ULL,2ULL})add(3,enabled,0,table(0,0,0,-1),table(0,0,0,-1),false,true);
 // A later duplicate must not be visited after a first hit.
 for(unsigned n:{17u,65u,257u}){
  auto a=table(8,n,1ULL<<63,0),b=table(8,n,1ULL<<63,0);a.values.back()=b.values.back()=1ULL<<63;add(4,1,1ULL<<63,a,b);
 }
 return out;
}
inline unsigned nodeWord(unsigned t,unsigned i){return NODE_WORD+t*MAX_NODES*4+4*((i*37)%MAX_NODES);}
inline void put(Store &s,unsigned word,U64 value){memcpy(s.input+8*word,&value,8);}
inline U64 get(const Store &s,unsigned word){U64 v;memcpy(&v,s.input+8*word,8);return v;}
inline void initialize(Store &s,const Plan &p,U64 base){
 s={};s.frame[5]=RESULT_SENTINEL;s.frame[0]=base+8*OPS_WORD;s.frame[1]=p.ip;
 put(s,OPS_WORD+2,p.enabled);put(s,OPS_WORD+10,p.gatedNull?0:base+8*PAIR_WORD);
 for(unsigned t=0;t<2;t++){
  const auto &a=t?p.notrace:p.filter;unsigned header=t?NOTRACE_WORD:FILTER_WORD,buckets=t?NOTRACE_BUCKET_WORD:FILTER_BUCKET_WORD;
  if(a.bits>8 || a.values.size()>MAX_NODES)std::abort();
  U64 address=a.absent?0:base+8*header;put(s,PAIR_WORD+(t?0:1),address);
  put(s,header,a.bits);put(s,header+1,base+8*buckets);put(s,header+2,a.count);put(s,header+3,a.flags);
  // Reverse insertion makes values[0] the first element in each bucket.
  for(unsigned i=a.values.size();i-->0;){
   unsigned at=nodeWord(t,i),key=hashKey(a.values[i],a.bits);U64 old=get(s,buckets+key);
   put(s,at,old);put(s,at+1,base+8*(buckets+key));put(s,at+2,a.values[i]);put(s,at+3,0x1122334455667788ULL^i);
   if(old)put(s,unsigned((old-base)/8)+1,base+8*at);put(s,buckets+key,base+8*at);
  }
 }
 if(p.alias)put(s,PAIR_WORD,get(s,PAIR_WORD+1));
}
