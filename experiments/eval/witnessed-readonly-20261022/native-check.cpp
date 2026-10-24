// SPDX-License-Identifier: GPL-2.0-only
#include <cstdint>
#include <cstdio>
#include <initializer_list>
struct Request {uint32_t count,seed;uint64_t result,elapsed;};
extern "C" int wk_scalar_native_invoke(unsigned,Request *);
extern "C" uint64_t wk_native_clock(){return 0;}
int main(){
 uint64_t calls=0;unsigned checked=0;
 for(unsigned seed=0;seed<4096;++seed)for(unsigned count:{0U,1U,4U,16U,64U}){
  Request r{count,seed,~uint64_t(0),~uint64_t(0)};
  // Both valid classes (NULL/complete empty table) have no operation flags.
  if(wk_scalar_native_invoke(0,&r)||r.result||r.elapsed){std::fprintf(stderr,"seed=%u,count=%u\n",seed,count);return 1;}
  ++checked;calls+=count;
 }
 Request invalid{16385,0,0,0};if(wk_scalar_native_invoke(0,&invalid)!=-22)return 2;
 std::printf("checked_requests,source_calls,seed_values,input_classes,rejected_invalid_count\n%u,%llu,4096,2,1\n",checked,(unsigned long long)calls);
}
