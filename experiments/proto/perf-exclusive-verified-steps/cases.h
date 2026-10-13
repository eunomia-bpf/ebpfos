// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <vector>
#include <algorithm>
#include <cstdlib>
#include <cstring>
#include "fixture.h"
struct Event {unsigned unit;int cpu;};
struct Plan {unsigned id,kind,capabilities;int cpu;bool nullContext;int selfAt;std::vector<Event> events;};
inline bool conflict(int a,int b){return a==b || a==-1 || b==-1;}
inline U64 expected(const Plan &p){
 if(!(p.capabilities&16))return 1;
 for(unsigned i=0;i<p.events.size();i++)if(int(i)==p.selfAt || (p.events[i].unit==0 && conflict(p.events[i].cpu,p.cpu)))return 0;
 return 1;
}
inline std::vector<Plan> plans(){
 std::vector<Plan> out;
 auto add=[&](unsigned kind,unsigned cap,int cpu,bool nullContext,int selfAt,std::vector<Event> events){out.push_back({unsigned(out.size()),kind,cap,cpu,nullContext,selfAt,events});};
 std::vector<unsigned> caps={0,1,16,17,0x80000000u,0x80000010u,~0u};
 std::vector<int> cpus={-1,-2,(-2147483647-1),0,1,7,2147483647};
 for(unsigned cap:caps)for(int query:cpus)for(int candidate:cpus)for(unsigned unit:{0u,1u,2u})add(0,cap,query,false,-1,{{unit,candidate}});
 for(unsigned cap:caps)for(int cpu:cpus){add(1,cap,cpu,false,-1,{});if(!(cap&16))add(2,cap,cpu,true,-1,{{0,cpu}});}
 for(unsigned n:{1u,7u,17u,65u,257u})for(unsigned cap:{16u,17u,~0u})for(int query:{-1,-2,0,(-2147483647-1),2147483647})for(unsigned pattern=0;pattern<3;pattern++)for(int witness:{-1,0,int(n/2),int(n)-1}){
  int different=query==0?1:0;std::vector<Event> events(n);
  for(unsigned i=0;i<n;i++)events[i]=pattern==0?Event{1,different}:pattern==1?Event{0,different}:Event{i%2?0u:2u,different};
  if(witness>=0)events[unsigned(witness)]={0,query};
  add(3,cap,query,false,-1,events);
 }
 // A list may contain the queried event itself: identity must still match.
 for(unsigned n:{1u,17u,65u,257u})for(int cpu:cpus)for(unsigned at:{0u,n/2,n-1})add(4,16,cpu,false,int(at),std::vector<Event>(n,{1,cpu}));
 return out;
}
inline unsigned eventOffset(unsigned i){return EVENTS_OFFSET+EVENT_BYTES*((i*37)%MAX_EVENTS);}
inline unsigned at(const Plan &p,unsigned i){return int(i)==p.selfAt?QUERY_OFFSET:eventOffset(i);}
inline void put(Store &s,unsigned off,U64 value,unsigned bytes=8){memcpy(s.input+off,&value,bytes);}
inline void initialize(Store &s,const Plan &p,U64 base){
 s={};s.frame[5]=RESULT_SENTINEL;s.frame[0]=base+QUERY_OFFSET;s.frame[1]=p.nullContext?0:base+CONTEXT_OFFSET;
 if(p.events.size()>MAX_EVENTS)std::abort();
 put(s,QUERY_OFFSET+152,base+UNIT_OFFSET);put(s,QUERY_OFFSET+668,unsigned(p.cpu),4);
 put(s,UNIT_OFFSET+92,p.capabilities,4);put(s,OTHER_UNIT_OFFSET+92,p.capabilities,4);
 U64 head=base+CONTEXT_OFFSET+80;
 put(s,CONTEXT_OFFSET+80,p.events.empty()?head:base+at(p,0));put(s,CONTEXT_OFFSET+88,p.events.empty()?head:base+at(p,unsigned(p.events.size()-1)));
 for(unsigned i=0;i<p.events.size();i++){
  unsigned off=at(p,i);const auto &e=p.events[i];
  put(s,off,i+1<p.events.size()?base+at(p,i+1):head);put(s,off+8,i?base+at(p,i-1):head);
  if(int(i)!=p.selfAt){put(s,off+152,e.unit==2?0:base+(e.unit?OTHER_UNIT_OFFSET:UNIT_OFFSET));put(s,off+668,unsigned(e.cpu),4);}
 }
}
