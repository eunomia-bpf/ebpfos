// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <vector>
#include <algorithm>
#include <cstdlib>
#include <cstring>
#include "fixture.h"
struct Table {unsigned bits;std::vector<U64> values;U64 count,flags;bool absent=false;};
struct Entry {U64 trampoline;unsigned pair;};
struct Plan {unsigned id,kind,current;U64 ip;bool sentinel;Table filter,notrace;std::vector<Entry> ops;};
inline U64 hashKey(U64 value,unsigned bits){return bits?(value*7046029254386353131ULL)>>(64-bits):0;}
inline bool empty(const Table &t){return t.absent || (!t.count && !(t.flags&1));}
inline bool matches(const Plan &p,unsigned pair){
 if(pair==1)return true;
 const auto &a=p.filter;const auto &b=pair==2?p.filter:p.notrace;
 auto contains=[&](const Table &t){return std::find(t.values.begin(),t.values.end(),p.ip)!=t.values.end();};
 return (empty(a)||contains(a))&&(empty(b)||!contains(b));
}
inline U64 expected(const Plan &p){
 for(unsigned i=p.current+1;i<p.ops.size();i++)if(p.ops[i].trampoline && matches(p,p.ops[i].pair))return ADDRESS_BASE+8*(OPS_WORD+25*i);
 return 0;
}
inline Table table(unsigned bits,unsigned n,U64 ip,int match){
 Table t={bits,{},n,0};U64 key=hashKey(ip,bits);
 for(U64 v=1;t.values.size()<n;v++)if(v!=ip&&hashKey(v,bits)==key)t.values.push_back(v);
 if(match>=0)t.values[unsigned(match)]=ip;return t;
}
inline std::vector<Plan> plans(){
 std::vector<Plan> out;
 auto add=[&](unsigned kind,unsigned current,U64 ip,bool sentinel,Table a,Table b,std::vector<Entry> ops){out.push_back({unsigned(out.size()),kind,current,ip,sentinel,a,b,ops});};
 // Entry zero is deliberately eligible: the iterator must advance past it.
 for(unsigned n:{0u,1u,7u,17u,65u,257u})for(bool end:{false,true}){
  std::vector<int> positions={-1};if(n)positions={-1,1,int(n/2)+1,int(n)};
  for(int hit:positions)for(U64 tramp:{1ULL,1ULL<<63,~0ULL}){
   std::vector<Entry> ops(n+1,{0,3});ops[0]={tramp,1};if(hit>=0)ops[hit]={tramp,1};
   add(0,0,~0ULL,end,table(0,0,~0ULL,-1),table(0,0,~0ULL,-1),ops);
   if(n)add(1,unsigned(n/2),~0ULL,end,table(0,0,~0ULL,-1),table(0,0,~0ULL,-1),ops);
  }
 }
 // One body containing two returning hash searches, at all three widths.
 for(unsigned n:{0u,1u,7u,17u,65u,257u})for(unsigned bits:{0u,2u,8u})for(U64 ip:{0ULL,~0ULL,1ULL<<63}){
  std::vector<int> positions={-1};if(n)positions={-1,0,int(n/2),int(n)-1};
  for(int a:positions)for(int b:positions)for(bool end:{false,true})add(2,0,ip,end,table(bits,n,ip,a),table(bits,n,ip,b),{{1,1},{1,0},{0,3},{1,1}});
 }
 // A group can exhaust hashes, advance ops, then begin different hashes.
 for(unsigned n:{7u,17u,65u})for(unsigned count:{1u,7u,17u})for(bool hit:{false,true})for(bool end:{false,true}){
  U64 ip=0x123456789abcdef0ULL;auto a=table(8,n,ip,hit?int(n)-1:-1),b=table(2,n,ip,hit?int(n/2):-1);
  std::vector<Entry> ops(count+2,{1,0});ops[0]={1,1};ops.back()={1,1};if(count>1)ops[2]={0,3};
  add(3,0,ip,end,a,b,ops);
 }
 for(U64 count:{0ULL,1ULL,~0ULL})for(U64 flags:{0ULL,1ULL,2ULL,3ULL})for(bool an:{false,true})for(bool bn:{false,true})for(unsigned pair:{0u,2u}){
  U64 ip=1ULL<<63;auto a=table(8,17,ip,8),b=table(2,17,ip,16);a.count=b.count=count;a.flags=b.flags=flags;a.absent=an;b.absent=bn;
  add(4,0,ip,true,a,b,{{1,1},{0,3},{1,pair},{1,1}});
 }
 // Duplicate keys stop each inner walk at the first matching entry.
 for(unsigned n:{17u,65u,257u}){
  U64 ip=~0ULL;auto a=table(8,n,ip,0),b=table(8,n,ip,0);a.values.back()=b.values.back()=ip;
  add(5,0,ip,true,a,b,{{1,1},{1,0},{1,1}});
 }
 return out;
}
inline unsigned nodeWord(unsigned t,unsigned i){return NODE_WORD+t*MAX_NODES*4+4*((i*37)%MAX_NODES);}
inline void put(Store &s,unsigned word,U64 value){memcpy(s.input+8*word,&value,8);}
inline U64 get(const Store &s,unsigned word){U64 v;memcpy(&v,s.input+8*word,8);return v;}
inline void initialize(Store &s,const Plan &p,U64 base,U64 sentinel){
 s={};s.frame[5]=RESULT_SENTINEL;s.frame[0]=base+8*REC_WORD;s.frame[1]=base+8*(OPS_WORD+25*p.current);put(s,REC_WORD,p.ip);
 if(p.ops.size()>MAX_OPS)std::abort();
 for(unsigned i=0;i<p.ops.size();i++){
  unsigned at=OPS_WORD+25*i;const auto &e=p.ops[i];
  put(s,at+1,i+1<p.ops.size()?base+8*(OPS_WORD+25*(i+1)):(p.sentinel?sentinel:0));
  put(s,at+16,e.trampoline);put(s,at+10,e.pair==3?0:base+8*(PAIR_WORD+5*e.pair));
 }
 for(unsigned t=0;t<2;t++){
  const auto &a=t?p.notrace:p.filter;unsigned header=t?NOTRACE_WORD:FILTER_WORD,buckets=t?NOTRACE_BUCKET_WORD:FILTER_BUCKET_WORD;
  if(a.bits>8 || a.values.size()>MAX_NODES)std::abort();
  U64 address=a.absent?0:base+8*header;put(s,PAIR_WORD+(t?0:1),address);
  put(s,header,a.bits);put(s,header+1,base+8*buckets);put(s,header+2,a.count);put(s,header+3,a.flags);
  for(unsigned i=a.values.size();i-->0;){
   unsigned at=nodeWord(t,i),key=hashKey(a.values[i],a.bits);U64 old=get(s,buckets+key);
   put(s,at,old);put(s,at+1,base+8*(buckets+key));put(s,at+2,a.values[i]);put(s,at+3,0x1122334455667788ULL^i);
   if(old)put(s,unsigned((old-base)/8)+1,base+8*at);put(s,buckets+key,base+8*at);
  }
 }
 put(s,PAIR_WORD+10,get(s,PAIR_WORD+1));put(s,PAIR_WORD+11,get(s,PAIR_WORD+1));
}
