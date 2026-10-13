// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <vector>
#include <algorithm>
#include <cstdlib>
#include <cstring>
#include "fixture.h"
struct Task {unsigned exitState;int exitSignal;bool empty;unsigned parentTgid;bool sameGroup,sameSession,gated;};
struct Plan {unsigned id,kind;int ignored;bool nullGroup;std::vector<Task> tasks;};
inline bool skipped(const Task &t){return (t.exitState && t.exitSignal>=0 && t.empty) || t.parentTgid==1;}
inline U64 expected(const Plan &p){
 if(p.nullGroup)return 1;
 for(unsigned i=0;i<p.tasks.size();i++)if(int(i)!=p.ignored){const auto &t=p.tasks[i];if(!skipped(t) && !t.sameGroup && t.sameSession)return 0;}
 return 1;
}
inline std::vector<Plan> plans(){
 std::vector<Plan> out;
 auto add=[&](unsigned kind,int ignored,bool nullGroup,std::vector<Task> tasks){out.push_back({unsigned(out.size()),kind,ignored,nullGroup,tasks});};
 for(unsigned state:{0u,1u,2u,0x80000000u,~0u})for(int signal:{-1,(-2147483647-1),0,1,2147483647})for(bool empty:{false,true})for(unsigned tgid:{0u,1u,2u,0x80000000u,~0u})for(bool group:{false,true})for(bool session:{false,true})for(bool ignored:{false,true})add(0,ignored?0:-1,false,{{state,signal,empty,tgid,group,session,false}});
 std::vector<Task> kinds={{0,-1,false,2,true,true,false},{0,-1,false,2,false,false,false},{1,0,true,2,false,true,false},{0,-1,false,1,false,true,false},{1,-1,true,2,true,true,false},{1,0,false,2,true,true,false}};
 // Long complete walks and witnesses at first/middle/last positions.
 for(unsigned n:{0u,1u,7u,17u,65u,257u})for(unsigned pattern=0;pattern<=kinds.size();pattern++){
  std::vector<Task> tasks(n);
  for(unsigned i=0;i<n;i++)tasks[i]=kinds[pattern==kinds.size()?i%kinds.size():pattern];
  add(1,-1,false,tasks);add(2,n?int(n/2):-1,false,tasks);
  if(n)for(unsigned at:{0u,n/2,n-1}){
   auto witness=tasks;witness[at]={0,-1,false,2,false,true,false};add(3,-1,false,witness);add(4,int(at),false,witness);
  }
 }
 // NULL gates deliberately remove fields that the source must not read.
 add(5,-1,true,{{0,-1,false,2,false,true,true}});
 for(unsigned n:{1u,17u,257u})for(unsigned gate=0;gate<4;gate++){
  auto t=gate==0?Task{0,-1,false,2,true,true,true}:gate==1?Task{1,0,true,2,false,true,true}:gate==2?Task{0,-1,false,1,false,true,true}:Task{0,-1,false,2,true,true,true};
  std::vector<Task> tasks(n,t);add(6,gate==0?int(n/2):-1,false,tasks);
 }
 return out;
}
inline unsigned physical(unsigned i){return (i*37)%MAX_TASKS;}
inline unsigned taskOffset(unsigned i){return TASK_OFFSET+physical(i)*TASK_BYTES;}
inline unsigned parentOffset(unsigned i){return PARENT_OFFSET+physical(i)*TASK_BYTES;}
inline unsigned signalOffset(unsigned i){return SIGNAL_OFFSET+physical(i)*SIGNAL_BYTES;}
inline unsigned parentSignalOffset(unsigned i){return PARENT_SIGNAL_OFFSET+physical(i)*SIGNAL_BYTES;}
inline void put(Store &s,unsigned offset,U64 value,unsigned bytes=8){memcpy(s.input+offset,&value,bytes);}
inline void initialize(Store &s,const Plan &p,U64 base){
 s={};s.frame[5]=RESULT_SENTINEL;s.frame[0]=p.nullGroup?0:base+GROUP_OFFSET;s.frame[1]=p.ignored<0?0:base+taskOffset(unsigned(p.ignored));
 if(p.tasks.size()>MAX_TASKS)std::abort();
 put(s,GROUP_OFFSET+64,p.tasks.empty()?0:base+taskOffset(0)+1240);
 for(unsigned i=0;i<p.tasks.size();i++){
  const auto &t=p.tasks[i];unsigned at=taskOffset(i),parent=parentOffset(i),signal=signalOffset(i),ps=parentSignalOffset(i);
  put(s,at+1240,i+1<p.tasks.size()?base+taskOffset(i+1)+1240:0);put(s,at+1248,i?base+taskOffset(i-1)+1240:base+GROUP_OFFSET+64);
  put(s,at+1000,t.exitState,4);put(s,at+1008,unsigned(t.exitSignal),4);
  put(s,at+1112,base+parent);put(s,at+1488,base+signal);put(s,at+1272,base+(t.empty?signal+16:at+1272));
  put(s,parent+1108,t.parentTgid,4);put(s,parent+1488,base+ps);
  put(s,ps+152,base+(t.sameGroup?GROUP_OFFSET:OTHER_GROUP_OFFSET));
  put(s,ps+160,base+(t.sameSession?SESSION_OFFSET:OTHER_SESSION_OFFSET));put(s,signal+160,base+SESSION_OFFSET);
  if(t.gated){
   if(int(i)==p.ignored){put(s,at+1112,0);put(s,at+1488,0);put(s,at+1272,0);}
   else if(t.exitState && t.exitSignal>=0 && t.empty)put(s,at+1112,0);
   else if(t.parentTgid==1){put(s,parent+1488,0);if(!t.exitState || t.exitSignal<0)put(s,at+1488,0);}
   else if(t.sameGroup)put(s,at+1488,0);
  }
 }
}
