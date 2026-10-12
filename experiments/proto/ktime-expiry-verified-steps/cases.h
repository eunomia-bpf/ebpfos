// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "fixture.h"
#include <vector>
#include <cstring>
#include <algorithm>
struct Plan {unsigned id,odd,retries,mode,mult,shift;U64 maximum,cycle;long long delta;};
static inline std::vector<Plan> plans() {
 std::vector<Plan> out;
 for(unsigned mult:{0u,1u,3u,1024u,~0u})for(unsigned shift:{0u,1u,31u,63u})for(U64 maximum:{0ULL,1ULL,1000000ULL})for(long long delta:{-1LL,0LL,1LL,999999LL,1000000LL,1000001LL})
  out.push_back({(unsigned)out.size(),0,0,0,mult,shift,maximum,out.size()%2?~0ULL-3:1234567ULL,delta});
 for(unsigned odd:{0u,1u,2u,7u,65u})for(unsigned retries:{0u,1u,3u,17u})for(unsigned mode:{0u,1u,2u})
  out.push_back({(unsigned)out.size(),odd,retries,mode,1024,3,1000000,~0ULL-7,10000});
 return out;
}
static inline void initialize(Store &s,const Plan &p) {
 s={};s.frame[0]=7;s.frame[2]=1000000000ULL+77+p.delta;s.frame[5]=SENTINEL;
 s.control[0]=p.cycle;s.control[1]=1000000000;s.control[2]=1234;s.control[3]=0xfffffffc;
 s.control[4]=p.odd;s.control[5]=p.retries;s.control[6]=p.mode;
 s.input[CYCLE_OFFSET/8]=p.cycle;s.input[BASE_OFFSET/8]=1000000000;s.input[XTIME_OFFSET/8]=1234;
 put32(&s,SEQ_OFFSET,0xfffffffc);put32(&s,ID_OFFSET,p.mode==1?8:7);
 put32(&s,READ_SHIFT_OFFSET,4);put32(&s,MULT_OFFSET,p.mult);put32(&s,SHIFT_OFFSET,p.shift);s.input[MAX_OFFSET/8]=p.maximum;
}
struct Answer {bool valid;U64 cycles;};
static inline Answer model(const Store &s,const Plan &p) {
 const U32 *words=(const U32 *)s.input;
 if(words[ID_OFFSET/4]!=7)return {false,SENTINEL};
 // Use wider arithmetic for an independent clamped conversion. Test inputs
 // keep the signed time difference and the configured product in range.
 __int128 base=(long long)s.input[BASE_OFFSET/8]+(s.input[XTIME_OFFSET/8]>>words[READ_SHIFT_OFFSET/4]);
 __int128 delta=(long long)s.frame[2]-base;
 delta=std::max((__int128)0,std::min(delta,(__int128)p.maximum));
 unsigned __int128 scaled=(unsigned __int128)delta*p.mult;
 U64 increment=(U64)(scaled/((unsigned __int128)1<<p.shift));
 return {true,s.input[CYCLE_OFFSET/8]+increment};
}
