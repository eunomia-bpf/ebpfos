// SPDX-License-Identifier: GPL-2.0-only
#include <cstdint>
#include <cstdio>
#include <initializer_list>
struct Request {uint32_t count,seed;uint64_t result,elapsed;};
extern "C" int wk_scalar_native_invoke(unsigned,Request *);
extern "C" uint64_t wk_native_clock(){return 0;}
static uint32_t rot(uint32_t x,unsigned n){return(x<<n)|(x>>(32-n));}
static void quarter(uint32_t &a,uint32_t &b,uint32_t &c,uint32_t &d){
 a+=b;d=rot(d^a,16);c+=d;b=rot(b^c,12);a+=b;d=rot(d^a,8);c+=d;b=rot(b^c,7);
}
static uint64_t reference(uint32_t seed){
 uint32_t x[16];for(unsigned i=0;i<16;++i)x[i]=seed^(0x9e3779b9U*(i+1));
 const unsigned rounds[]={0,8,12,20};
 for(unsigned i=0;i<rounds[seed&3];i+=2){
  quarter(x[0],x[4],x[8],x[12]);quarter(x[1],x[5],x[9],x[13]);quarter(x[2],x[6],x[10],x[14]);quarter(x[3],x[7],x[11],x[15]);
  quarter(x[0],x[5],x[10],x[15]);quarter(x[1],x[6],x[11],x[12]);quarter(x[2],x[7],x[8],x[13]);quarter(x[3],x[4],x[9],x[14]);
 }
 uint64_t h=0;for(auto v:x)h=h*1099511628211ULL^v;return h;
}
int main(){
 unsigned checked=0;uint64_t calls=0;
 for(unsigned seed=0;seed<4096;++seed)for(unsigned count:{0U,1U,4U,16U,64U}){
  Request r{count,seed,0,~uint64_t(0)};uint64_t expected=0;
  for(unsigned i=0;i<count;++i)expected+=reference(seed+i*1664525U);
  if(wk_scalar_native_invoke(0,&r)||r.result!=expected||r.elapsed){std::fprintf(stderr,"seed=%u,count=%u\n",seed,count);return 1;}
  ++checked;calls+=count;
 }
 Request invalid{16385,0,0,0};if(wk_scalar_native_invoke(0,&invalid)!=-22)return 2;
 std::printf("checked_requests,source_calls,seed_values,round_classes,rejected_invalid_count\n%u,%llu,4096,4,1\n",checked,(unsigned long long)calls);
}
