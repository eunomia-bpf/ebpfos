// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <vector>
#include <cstdlib>
#include <cstring>
#include <climits>
#include "fixture.h"
struct Plan {unsigned id,kind,records,profile,ids;int query;bool nullPacket,shortEnd;};
inline unsigned pages(const Plan &p,unsigned i){return p.profile==0?2:p.profile==1?i%5:(p.records-i)%5;}
inline int cpu(const Plan &p,unsigned i){return p.ids==0?int(i):p.ids==1?int(2*i+1):p.ids==2?int(p.records-1-i):i==1?2:int(i);}
inline unsigned record(const Plan &p,unsigned i){unsigned off=FIRST_OFFSET;for(unsigned j=0;j<i;j++)off+=16+8*pages(p,j);return off;}
inline unsigned end(const Plan &p){return record(p,p.records);}
inline std::vector<Plan> plans(){
 std::vector<Plan> out;
 auto add=[&](unsigned kind,unsigned n,unsigned profile,unsigned ids,int query,bool null=false,bool shortEnd=false){out.push_back({unsigned(out.size()),kind,n,profile,ids,query,null,shortEnd});};
 for(unsigned n:{0u,1u,2u,7u,17u,65u,257u})for(unsigned profile:{0u,1u,2u})for(unsigned ids:{0u,1u,2u}){
  if(!n){for(int q:{0,1,4096})add(0,n,profile,ids,q);continue;}
  Plan p={0,0,n,profile,ids,0,false,false};
  for(int q:{0,cpu(p,0),cpu(p,n/2),cpu(p,n-1),int(2*n+1),4096})add(0,n,profile,ids,q);
 }
 for(unsigned n:{7u,17u,65u})for(int q:{0,1,2,3,4096})add(1,n,0,3,q);
 for(unsigned n:{7u,17u,65u})for(unsigned profile:{0u,1u,2u})add(2,n,profile,1,int(2*n-1),false,true);
 for(unsigned profile:{0u,1u,2u})add(3,17,profile,1,1,true);
 for(unsigned profile:{0u,1u,2u})add(4,17,profile,1,INT_MAX);
 return out;
}
inline void put(Store &s,unsigned off,U64 value,unsigned width=8){memcpy(s.input+off,&value,width);}
inline unsigned get32(const Store &s,unsigned off){unsigned v;memcpy(&v,s.input+off,4);return v;}
inline U64 expected(const Store &s,const Plan &p){
 if(p.nullPacket || !p.records)return 0;
 unsigned limit=p.shortEnd?FIRST_OFFSET:end(p);U64 hint=FIRST_OFFSET+U64(16+8*pages(p,0))*unsigned(p.query);
 if(hint<limit && int(get32(s,unsigned(hint)))==p.query)return ADDRESS_BASE+hint;
 for(unsigned i=0;i<p.records;i++)if(cpu(p,i)==p.query)return ADDRESS_BASE+record(p,i);
 return 0;
}
inline void initialize(Store &s,const Plan &p,U64 base){
 if(p.records>MAX_RECORDS || end(p)>INPUT_BYTES)std::abort();s={};memset(s.input,0xa7,INPUT_BYTES);
 s.frame[0]=p.nullPacket?0:base+PACKET_OFFSET;s.frame[1]=unsigned(p.query);s.frame[5]=RESULT_SENTINEL;
 put(s,PACKET_OFFSET,p.records,4);put(s,PACKET_OFFSET+8,(p.shortEnd?FIRST_OFFSET:end(p))-PACKET_OFFSET);
 for(unsigned i=0;i<p.records;i++){
  unsigned off=record(p,i),n=pages(p,i);put(s,off,unsigned(cpu(p,i)),4);put(s,off+4,n,4);
  put(s,off+8,0x11223344dead0000ULL+i*4096);
  for(unsigned j=0;j<n;j++)put(s,off+16+8*j,0x55667788beef0000ULL+(i*16+j)*4096);
 }
}
