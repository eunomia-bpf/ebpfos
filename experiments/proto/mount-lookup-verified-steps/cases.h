// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "fixture.h"
#include <cstring>
#include <vector>
struct Plan {unsigned id,bits,nodes,mode,low,pattern;};
inline std::vector<Plan> plans() {
 std::vector<Plan> out;auto add=[&](unsigned bits,unsigned nodes,unsigned mode,unsigned low,unsigned pattern){out.push_back({unsigned(out.size()),bits,nodes,mode,low,pattern});};
 for(unsigned bits:{0u,1u,3u,5u})for(unsigned low:{0u,8u,32u,56u})for(unsigned nodes:{0u,1u,2u,17u,64u})for(unsigned mode=0;mode<(nodes?5u:1u);mode++)add(bits,nodes,mode,low,0);
 for(unsigned nodes:{257u,1024u})for(unsigned bits:{0u,5u})for(unsigned low:{0u,56u})for(unsigned mode:{0u,1u,3u,4u})add(bits,nodes,mode,low,0);
 for(unsigned nodes:{17u,1024u})for(unsigned pattern:{1u,2u,3u})for(unsigned mode:{0u,3u})add(5,nodes,mode,32,pattern);
 return out;
}
inline unsigned hashKey(U64 mount,U64 dentry,unsigned bits){U64 sum=(mount>>6)+(dentry>>6);return (sum+(sum>>bits))&((1u<<bits)-1);}
inline unsigned nodeOffset(unsigned ordinal){return NODE_OFFSET+NODE_BYTES*((ordinal*73)%MAX_NODES);}
inline U64 initialize(Store &s,const Plan &p,U64 base) {
 s={};s.frame[0]=base;s.frame[1]=base+PARENT_OFFSET+p.low+MOUNT_FIELD;s.frame[2]=base+DENTRY_OFFSET+p.low;s.frame[5]=0xdeadbeef;
 s.input[0]=p.bits;s.input[1]=(1u<<p.bits)-1;s.input[2]=base+BUCKET_OFFSET;
 unsigned bucket=hashKey(s.frame[1],s.frame[2],p.bits),position=p.mode==1?0:p.mode==2?p.nodes/2:p.mode==3?p.nodes-1:p.nodes/3;
 if(p.nodes)s.input[BUCKET_OFFSET/8+bucket]=base+nodeOffset(0);
 U64 delta=512ULL<<(2*p.bits); // Both wrong identities still hash to this bucket.
 for(unsigned i=0;i<p.nodes;i++) {
  unsigned at=nodeOffset(i)/8;bool match=p.mode && (i==position || (p.mode==4 && i==p.nodes-1));unsigned mismatch=p.pattern?p.pattern-1:i%3;
  bool parentRight=match || mismatch==1,pointRight=match || mismatch==0;
  s.input[at]=i+1<p.nodes?base+nodeOffset(i+1):0;s.input[at+1]=base+(i?nodeOffset(i-1):BUCKET_OFFSET+bucket*8);
  s.input[at+PARENT_FIELD/8]=base+PARENT_OFFSET+p.low+(parentRight?0:delta);
  s.input[at+POINT_FIELD/8]=s.frame[2]+(pointRight?0:delta);
  if(hashKey(s.input[at+PARENT_FIELD/8]+MOUNT_FIELD,s.input[at+POINT_FIELD/8],p.bits)!=bucket)__builtin_trap();
  for(unsigned j=4;j<NODE_BYTES/8;j++)s.input[at+j]=0x1122334455667788ULL^i^j;
 }
 return p.nodes && p.mode?nodeOffset(position):0;
}
inline bool bucketRead(U64 offset){return offset>=BUCKET_OFFSET && offset<BUCKET_OFFSET+8*BUCKETS;}
