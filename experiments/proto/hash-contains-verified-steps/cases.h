// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <vector>
#include "fixture.h"
struct Table {unsigned nodes,mode;U64 count,flags;bool absent;};
struct Plan {unsigned id,bits;U64 query;Table filter,notrace;bool alias;};
inline std::vector<Table> tables() {
 return {{0,0,0,0,true},{0,0,0,0,false},{0,0,0,2,false},
         {0,0,0,1,false},{0,0,1,0,false},
         {1,0,1,0,false},{1,1,1,0,false},
         {17,0,17,0,false},{17,1,17,0,false},{17,2,17,0,false},
         {17,3,17,0,false},{17,4,17,0,false},
         {17,0,1,0,false},{17,3,1,0,false},
         {17,0,0,1,false},{17,3,0,1,false}};
}
inline std::vector<Plan> plans() {
 std::vector<Plan> out;auto add=[&](unsigned bits,U64 query,Table a,Table b,bool alias=false){out.push_back({unsigned(out.size()),bits,query,a,b,alias});};
 for(unsigned bits:{0u,3u,8u})for(U64 query:{0ULL,~0ULL,1ULL<<63})for(auto a:tables())for(auto b:tables())add(bits,query,a,b);
 for(unsigned nodes:{257u,1024u,2048u}) {
  Table tail={nodes,3,1,0,false},miss={nodes,0,1,0,false},empty={0,0,0,0,false};
  add(0,123,tail,miss);add(0,123,tail,tail);add(0,123,miss,tail);add(0,123,empty,miss);
 }
 for(U64 query:{0ULL,~0ULL,1ULL<<63})for(auto a:tables())add(3,query,a,a,true);
 return out;
}
inline U64 hashKey(U64 ip,unsigned bits){return bits?(ip*7046029254386353131ULL)>>(64-bits):0;}
inline unsigned nodeWord(unsigned table,unsigned position){return NODE_WORD+table*4*MAX_NODES+4*((position*73)%MAX_NODES);}
inline bool empty(const Table &t){return t.absent || (!t.count && !(t.flags&1));}
inline bool expected(const Plan &p){const auto &b=p.alias?p.filter:p.notrace;return (empty(p.filter) || (p.filter.nodes && p.filter.mode)) && (empty(b) || !(b.nodes && b.mode));}
inline void initialize(Store &s,const Plan &p,U64 base) {
 s={};s.frame[0]=base;s.frame[1]=base;s.frame[2]=p.query;
 for(unsigned t=0;t<2;t++) {
  auto a=t?p.notrace:p.filter;unsigned header=t?NOTRACE_WORD:FILTER_WORD,buckets=t?NOTRACE_BUCKET_WORD:FILTER_BUCKET_WORD;
  s.input[t?0:1]=a.absent?0:base+8*header;s.input[header]=p.bits;s.input[header+1]=base+8*buckets;s.input[header+2]=a.count;s.input[header+3]=a.flags;
  unsigned key=hashKey(p.query,p.bits),position=a.mode==1?0:a.mode==2?a.nodes/2:a.mode==3?a.nodes-1:a.nodes/3;U64 candidate=0;
  if(a.nodes)s.input[buckets+key]=base+8*nodeWord(t,0);
  for(unsigned i=0;i<a.nodes;i++) {
   unsigned at=nodeWord(t,i);while(candidate==p.query || hashKey(candidate,p.bits)!=key)candidate++;
   s.input[at]=i+1<a.nodes?base+8*nodeWord(t,i+1):0;s.input[at+1]=base+8*(i?nodeWord(t,i-1):buckets+key);
   s.input[at+2]=a.mode && (i==position || (a.mode==4 && i==a.nodes-1))?p.query:candidate++;s.input[at+3]=0x1122334455667788ULL^i;
  }
  if(p.bits && a.nodes<MAX_NODES) {
   unsigned other=key^1,at=nodeWord(t,a.nodes);U64 ip=p.query+1;while(hashKey(ip,p.bits)!=other)ip++;
   s.input[buckets+other]=base+8*at;s.input[at+1]=base+8*(buckets+other);s.input[at+2]=ip;
  }
 }
 if(p.alias)s.input[0]=s.input[1];
}
