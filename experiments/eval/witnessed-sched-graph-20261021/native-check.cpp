// SPDX-License-Identifier: GPL-2.0-only
#include <cstdint>
#include <cstdio>
#include <initializer_list>
struct request {std::uint32_t count,seed;std::uint64_t result,elapsed;};
extern "C" int wk_scalar_native_invoke(unsigned,request *);
extern "C" unsigned long long wk_native_clock(){return 0;}
int main(){
 std::puts("seed,count,result");
 for(unsigned base:{0U,0x20000U,0x7fffff00U,0x80000000U,0xffffff00U})
  for(unsigned i=0;i<256;++i)for(unsigned count:{0U,1U,16U,64U}){
   request input{count,base+i,0,0};if(wk_scalar_native_invoke(0,&input))return 1;
   std::printf("%u,%u,%llu\n",input.seed,count,(unsigned long long)input.result);
  }
}
