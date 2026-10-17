// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <cstdint>
#include <vector>
#include "fixture.h"
struct Plan {unsigned id;int64_t sec;U64 nsec,floor,offset;unsigned seq,odd,retries;U64 advance;};
inline std::vector<Plan> plans() {
 std::vector<Plan> out;auto add=[&](int64_t sec,U64 ns,U64 target,unsigned odd,unsigned retries,U64 advance){U64 offset=out.size()%3==0?U64(-3000000000LL):out.size()%3==1?0:7000000000ULL;out.push_back({unsigned(out.size()),sec,ns,target-offset,offset,unsigned(out.size()%2?0xfffffffe:2),odd,retries,advance});};
 for(int64_t sec:{-2LL,-1LL,0LL,1LL,1700000000LL,9223372035LL,9223372036LL})for(U64 ns:{0ULL,1ULL,999999999ULL})for(int64_t target:std::vector<int64_t>{INT64_MIN,-1000000001LL,-1LL,0LL,1LL,1000000001LL,INT64_MAX})add(sec,ns,U64(target),0,0,0);
 for(int64_t sec:{0LL,1LL,1700000000LL})for(U64 ns:{0ULL,500000000ULL,999999999ULL})for(int delta:{-1,0,1})add(sec,ns,U64(sec)*1000000000+ns+delta,0,0,0);
 for(int64_t sec:{-1LL,0LL,1700000000LL})for(unsigned odd:{0u,1u,2u,17u,257u})for(unsigned retries:{0u,1u,2u,16u})for(U64 advance:{0ULL,10000000000000ULL})add(sec,500000000,U64(sec)*1000000000+500000001,odd,retries,advance);
 return out;
}
inline void initialize(Store &s,const Plan &p) {
 s={};s.input[0]=p.floor;s.input[SEQ_OFFSET/8]=p.seq;s.input[SEC_OFFSET/8]=U64(p.sec);s.input[NSEC_OFFSET/8]=p.nsec;s.input[REAL_OFFSET/8]=p.offset;
 s.control[0]=U64(p.sec);s.control[1]=p.nsec;s.control[2]=p.offset;s.control[3]=p.seq;s.control[4]=p.odd;s.control[5]=p.retries;s.control[6]=p.advance;
}
struct Stamp {U64 sec,nsec;};
inline Stamp model(U64 floor,U64 sec,U64 ns,U64 offset) {
 __int128 wall=__int128(floor)+offset;wall&=(__int128(1)<<64)-1;if(wall&(__int128(1)<<63))wall-=__int128(1)<<64;
 __int128 coarse=int64_t(sec)>=9223372036LL?__int128(INT64_MAX):__int128(int64_t(sec))*1000000000+ns;
 if(wall<=coarse)return {sec,ns};
 __int128 seconds=wall/1000000000,rem=wall%1000000000;if(rem<0){seconds--;rem+=1000000000;}return {U64(seconds),U64(rem)};
}
inline Stamp expected(const Store &s,const Plan &p,bool fresh=false){return model(p.floor+(fresh?p.advance:0),s.input[SEC_OFFSET/8],s.input[NSEC_OFFSET/8],s.input[REAL_OFFSET/8]);}
inline bool equal(Stamp a,Stamp b){return a.sec==b.sec && a.nsec==b.nsec;}
