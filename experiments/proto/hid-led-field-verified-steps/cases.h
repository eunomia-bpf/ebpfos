// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <vector>
#include <cstdlib>
#include <cstring>
#include "fixture.h"
struct Plan {unsigned id,kind,reports,fields,usages,variant;int matchField,matchUsage;bool duplicate;};
inline std::vector<Plan> plans(){
 std::vector<Plan> out;
 auto add=[&](unsigned kind,unsigned r,unsigned f,unsigned u,int field,int usage,unsigned variant=0,bool duplicate=false){out.push_back({unsigned(out.size()),kind,r,f,u,variant,field,usage,duplicate});};
 for(unsigned r:{0u,1u,3u})for(unsigned f:{0u,1u,7u,17u})for(unsigned u:{0u,1u,7u,17u}){
  if(!r || !f || !u){for(unsigned v:{0u,1u,2u})add(0,r,f,u,-1,-1,v);continue;}
  for(unsigned v:{0u,1u,2u}){
   add(0,r,f,u,-1,-1,v);
   for(int field:{0,int(r*f/2),int(r*f)-1})for(int usage:{0,int(u/2),int(u)-1})add(0,r,f,u,field,usage,v);
  }
 }
 for(unsigned f:{1u,17u,65u})for(unsigned u:{1u,65u})for(int field:{-1,0,int(f/2),int(f)-1})for(int usage:{0,int(u/2),int(u)-1})add(1,1,f,u,field,field<0?-1:usage);
 for(int field:{-1,0,128,255})add(2,1,256,1,field,field<0?-1:0);
 for(int field:{-1,0,8,16})for(int usage:{0,128,256})add(3,1,17,257,field,field<0?-1:usage);
 for(unsigned variant:{0u,1u,2u})for(int field:{0,3,14})add(4,3,7,17,field,8,variant,true);
 // Interspersed fields with zero usages; choose a match in a nonempty field.
 for(unsigned r:{1u,3u})for(int field:{-1,1,int(r*7)-2})add(5,r,7,17,field,field<0?-1:16);
 return out;
}
inline bool skipped(const Plan &p,unsigned flat){return p.kind==5 && flat%3==0;}
inline U64 expected(const Plan &p,U64 base){return p.matchField<0?0:base+FIELD_OFFSET+FIELD_STRIDE*unsigned(p.matchField);}
inline void put(Store &s,unsigned offset,U64 value,unsigned width=8){memcpy(s.input+offset,&value,width);}
inline void initialize(Store &s,const Plan &p,U64 base){
 if(p.reports>MAX_REPORTS || p.fields>256 || p.reports*p.fields>MAX_FIELDS || p.usages>MAX_USAGES)std::abort();
 s={};memset(s.input,0xa7,INPUT_BYTES);s.frame[0]=base+DEVICE_OFFSET;s.frame[5]=RESULT_SENTINEL;
 auto report=[&](unsigned i){return base+REPORT_OFFSET+REPORT_STRIDE*i;};U64 head=base+HEAD_OFFSET;
 put(s,HEAD_OFFSET,p.reports?report(0):head);put(s,HEAD_OFFSET+8,p.reports?report(p.reports-1):head);
 for(unsigned u=0;u<p.usages;u++){
  unsigned char value=p.variant==0?0:p.variant==1?16:255;
  put(s,MISS_USAGE_OFFSET+28*u+16,value,1);put(s,HIT_USAGE_OFFSET+28*u+16,int(u)==p.matchUsage?17:value,1);
 }
 for(unsigned r=0;r<p.reports;r++){
  unsigned at=REPORT_OFFSET+REPORT_STRIDE*r;
  put(s,at,r+1<p.reports?report(r+1):head);put(s,at+8,r?report(r-1):head);put(s,at+2120,p.fields,4);
  for(unsigned i=0;i<p.fields;i++){
   unsigned flat=r*p.fields+i,field=FIELD_OFFSET+FIELD_STRIDE*flat;put(s,at+64+8*i,base+field);
   bool match=int(flat)==p.matchField || (p.duplicate && flat+1==p.reports*p.fields);
   unsigned count=skipped(p,flat)?0:p.usages;put(s,field+24,count,4);
   put(s,field+16,count?base+(match?HIT_USAGE_OFFSET:MISS_USAGE_OFFSET):0);
  }
 }
}
