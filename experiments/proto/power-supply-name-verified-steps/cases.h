// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <vector>
#include <cstdlib>
#include <cstring>
#include "fixture.h"
struct Plan {unsigned id,kind,mode,fromCount,toCount,length;int fromHit,toHit;bool nullName,prefix,duplicate,aliasName,nullUnusedDesc;};
inline std::vector<Plan> plans(){
 std::vector<Plan> out;
 auto add=[&](unsigned kind,unsigned mode,unsigned fc,unsigned tc,unsigned len,int fh,int th,bool nullName=false,bool prefix=false,bool duplicate=false,bool aliasName=false,bool unused=false){out.push_back({unsigned(out.size()),kind,mode,fc,tc,len,fh,th,nullName,prefix,duplicate,aliasName,unused});};
 // mode 0 none, 1 from only, 2 to only, 3 both (from takes precedence).
 for(unsigned n:{0u,1u,7u,17u,65u})for(unsigned mode:{1u,2u,3u})for(unsigned len:{0u,7u,31u}){
  std::vector<int> hits={-1};if(n)hits={-1,0,int(n/2),int(n)-1};
  for(int hit:hits)for(bool null:{false,true})for(bool prefix:{false,true}){
   unsigned tc=mode==3?n/2+1:n;
   add(0,mode,n,tc,len,mode==2?(n?0:-1):hit,mode==2?hit:(hit<0?0:-1),null,prefix);
  }
 }
 for(unsigned mode:{1u,2u,3u})for(int hit:{-1,0,128,256})add(1,mode,257,257,7,mode==2?0:hit,mode==2?hit:(hit<0?0:-1));
 for(unsigned mode:{1u,2u,3u})for(int hit:{-1,0,8,16})add(2,mode,17,17,63,mode==2?0:hit,mode==2?hit:(hit<0?0:-1),false,true);
 for(unsigned mode:{1u,2u,3u})for(int hit:{0,8})add(3,mode,17,17,7,mode==2?0:hit,mode==2?hit:0,false,false,true);
 for(unsigned mode:{1u,2u,3u})add(4,mode,7,7,7,3,3,false,false,false,true);
 for(unsigned mode:{1u,2u,3u})add(5,mode,7,7,7,3,3,false,false,false,false,true);
 for(bool null:{false,true})add(6,0,0,0,7,-1,-1,null);
 return out;
}
inline bool fromMode(const Plan &p){return p.mode&1;}
inline bool expected(const Plan &p){if(!p.mode || p.nullName)return false;return fromMode(p)?p.fromHit>=0:p.toHit>=0;}
inline void put(Store &s,unsigned off,U64 value,unsigned width=8){memcpy(s.input+off,&value,width);}
inline void initialize(Store &s,const Plan &p,U64 base){
 if(p.fromCount>MAX_NAMES || p.toCount>MAX_NAMES || p.length>=NAME_STRIDE)std::abort();
 s={};memset(s.input,0xa7,INPUT_BYTES);s.frame[0]=base+SUPPLIER_OFFSET;s.frame[1]=base+SUPPLY_OFFSET;s.frame[5]=RESULT_SENTINEL;
 bool from=fromMode(p);
 put(s,SUPPLIER_OFFSET,p.nullUnusedDesc&&!from?0:base+DESC_FROM_OFFSET);
 put(s,SUPPLY_OFFSET,p.nullUnusedDesc&&from?0:base+DESC_TO_OFFSET);
 put(s,SUPPLY_OFFSET+24,p.mode&1?base+FROM_ARRAY_OFFSET:0);put(s,SUPPLIER_OFFSET+8,p.mode&2?base+TO_ARRAY_OFFSET:0);
 put(s,SUPPLY_OFFSET+32,p.fromCount);put(s,SUPPLIER_OFFSET+16,p.toCount);
 put(s,DESC_FROM_OFFSET,p.nullName&&from?0:base+QUERY_FROM_OFFSET);put(s,DESC_TO_OFFSET,p.nullName&&!from?0:base+QUERY_TO_OFFSET);
 for(unsigned t=0;t<2;t++){
  unsigned query=t?QUERY_TO_OFFSET:QUERY_FROM_OFFSET,array=t?TO_ARRAY_OFFSET:FROM_ARRAY_OFFSET,names=t?TO_NAMES_OFFSET:FROM_NAMES_OFFSET,count=t?p.toCount:p.fromCount;int hit=t?p.toHit:p.fromHit;
  for(unsigned i=0;i<p.length;i++)s.input[query+i]=(unsigned char)('a'+(i+t)%23);s.input[query+p.length]=0;
  for(unsigned i=0;i<count;i++){
   unsigned name=names+NAME_STRIDE*i;bool same=int(i)==hit || (p.duplicate && i+1==count && hit>=0);
   memcpy(s.input+name,s.input+query,p.length+1);
   if(!same){if(!p.length){s.input[name]='x';s.input[name+1]=0;}else s.input[name+(p.prefix?p.length-1:0)]^=0x80;}
   put(s,array+8*i,base+(same&&p.aliasName?query:name));
  }
 }
}
