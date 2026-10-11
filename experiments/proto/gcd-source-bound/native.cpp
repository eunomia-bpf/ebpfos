// SPDX-License-Identifier: GPL-2.0-only
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <numeric>
#include <vector>
extern "C" uint64_t saved_gcd_0(uint64_t,uint64_t),saved_gcd_1(uint64_t,uint64_t),saved_gcd_2(uint64_t,uint64_t),saved_gcd_3(uint64_t,uint64_t),saved_gcd_4(uint64_t,uint64_t),saved_gcd_5(uint64_t,uint64_t);
extern "C" int32_t native_0_efficient_ffs_key;
static uint64_t seed=0x7348137324a91321ULL;
static uint64_t random_word(){seed^=seed<<13;seed^=seed>>7;seed^=seed<<17;return seed;}
static unsigned visits(uint64_t a,uint64_t b,unsigned &violations) {
 if(!a||!b)return 0;b>>=__builtin_ctzll(b);if(b==1)return 0;
 a>>=__builtin_ctzll(a);if(a==1)return 0;
 unsigned n=0;
 for(;;) {
  ++n;if(a==b)return n;
  __uint128_t before=(__uint128_t)a+b;
  uint64_t m=std::min(a,b),delta=std::max(a,b)-m;
  uint64_t next=delta>>__builtin_ctzll(delta);
  if((__uint128_t)m+next>before/2)++violations;
  if(next==1)return n;a=next;b=m;
 }
}
int main() {
 puts("id,kind,a,b,oracle,full_fast,full_slow,fast,unfold,outline,outlined_unfold,bad,short_unfold_bad,reference_visits,potential_violations");
 unsigned long id=0,bad=0;unsigned violations=0;
 auto check=[&](const char *kind,uint64_t a,uint64_t b) {
  auto expected=std::gcd(a,b);native_0_efficient_ffs_key=1;auto full=saved_gcd_0(a,b);native_0_efficient_ffs_key=0;auto slow=saved_gcd_0(a,b);
  auto fast=saved_gcd_1(a,b),unfold=saved_gcd_2(a,b),outlined=saved_gcd_3(a,b),both=saved_gcd_4(a,b),shortened=saved_gcd_5(a,b);
  unsigned v=0,n=visits(a,b,v);unsigned error=(full!=expected||slow!=expected||fast!=expected||unfold!=expected||outlined!=expected||both!=expected||v||n>65);bad+=error;violations+=v;
  printf("%lu,%s,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%u,%u,%u,%u\n",id++,kind,(unsigned long long)a,(unsigned long long)b,(unsigned long long)expected,(unsigned long long)full,(unsigned long long)slow,(unsigned long long)fast,(unsigned long long)unfold,(unsigned long long)outlined,(unsigned long long)both,error,unsigned(shortened!=expected),n,v);
 };
 for(uint64_t a=0;a<256;a++)for(uint64_t b=0;b<256;b++)check("u8-grid",a,b);
 std::vector<uint64_t> edges={0,1,2,3,UINT64_MAX,UINT64_MAX-1};
 for(unsigned i=0;i<64;i++){auto p=1ULL<<i;edges.push_back(p);edges.push_back(p-1);edges.push_back(p+1);}
 std::sort(edges.begin(),edges.end());edges.erase(std::unique(edges.begin(),edges.end()),edges.end());
 for(auto a:edges)for(auto b:edges)check("width-edges",a,b);
 for(unsigned i=0;i<8192;i++){auto a=random_word(),b=random_word();check("random-u64",a,b);}
 for(unsigned i=0;i<2048;i++){auto a=3*(random_word()>>2),b=3*(random_word()>>2);check("common-three",a,b);}
 fprintf(stderr,"cases=%lu mismatches=%u potential_violations=%u edge_values=%zu\n",id,bad,violations,edges.size());return bad?1:0;
}
