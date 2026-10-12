// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "fixture.h"
#include <vector>
#include <utility>
#include <cstring>
struct Plan {unsigned id;int key;unsigned sequence,mult,shift,retries,delta;U64 offset,jiffies;};
inline std::vector<Plan> plans() {
 std::vector<Plan> out;auto add=[&](int key,unsigned seq,unsigned mult,unsigned shift,U64 offset,unsigned retries,unsigned delta,U64 jiffies){out.push_back({unsigned(out.size()),key,seq,mult,shift,retries,delta,offset,jiffies});};
 for(int key:{-1,0})for(U64 jiffies:{0ULL,4294892296ULL,4294892295ULL,4294892297ULL,0x100000000ULL,~0ULL,0x8000000000000000ULL})add(key,0,1,0,0,0,1,jiffies);
 for(int key:{1,2})for(unsigned seq:{0u,1u,2u,0xfffffffeu,0xffffffffu})for(unsigned mult:{0u,1u,3u,0x80000000u,0xffffffffu})for(unsigned shift:{0u,1u,31u,32u,63u,64u,95u,96u,127u})for(U64 offset:{0ULL,~0ULL,0x8000000000000000ULL})add(key,seq,mult,shift,offset,0,1,0);
 for(unsigned retries:{1u,2u,15u,16u,17u,255u,256u,257u,1024u})for(unsigned seq:{0u,1u,0xfffffffeu,0xffffffffu})for(unsigned delta:{1u,2u})for(unsigned shift:{0u,32u,64u,127u})add(1,seq,0xffffffffu,shift,~0ULL,retries,delta,0);
 return out;
}
inline void initialize(Store &s,const Plan &p) {
 s={};s.frame[5]=0xdeadbeef;s.globals[0]=(unsigned)p.key;s.globals[1]=p.jiffies;s.control[0]=p.retries;s.control[1]=p.delta;s.control[2]=p.mult;s.control[3]=p.shift;s.control[4]=p.offset;put_word(&s,32,p.sequence);set_data(&s,0);
}
inline unsigned __int128 model_wide(const Store &s,U64 counter) {
 unsigned bank=word(&s,32)&1;return (((unsigned __int128)counter*word(&s,bank*16))>>word(&s,bank*16+4))+s.area[bank*2+1];
}
inline U64 model(const Store &s,U64 counter) {return (int)(unsigned)s.globals[0]>0?(U64)model_wide(s,counter):s.globals[1]*4000000ULL-17179569184000000ULL;}
