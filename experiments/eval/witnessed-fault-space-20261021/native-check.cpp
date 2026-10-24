// SPDX-License-Identifier: GPL-2.0-only
#include <cstdint>
#include <cstdio>
#include <initializer_list>
struct request {std::uint32_t count,seed;std::uint64_t result,elapsed;};
extern "C" bool fault_in_kernel_space(std::uint64_t);
extern "C" int wk_scalar_native_invoke(unsigned,request *);
extern "C" unsigned long long wk_native_clock(){return 0;}
static bool oracle(std::uint64_t address){
 return address>=0x7ffffffff000ULL && !(address>=0xffffffffff600000ULL && address<0xffffffffff601000ULL);
}
static const std::uint64_t addresses[]={0,1,4095,4096,0x7fffffffefffULL,0x7ffffffff000ULL,0x7fffffffffffULL,0x800000000000ULL,0xffffffffff5fffffULL,0xffffffffff600000ULL,0xffffffffff600001ULL,0xffffffffff600fffULL,0xffffffffff601000ULL,0xffff800000000000ULL,0xffffffff81000000ULL,~std::uint64_t(0)};
int main(){
 std::puts("kind,seed,count,result");
 unsigned index=0;
 for(auto center:addresses)for(int offset=-16;offset<=16;++offset){
  auto value=center+offset;bool result=fault_in_kernel_space(value);if(result!=oracle(value))return 1;
  std::printf("boundary,%u,1,%u\n",index++,result);
 }
 for(unsigned base:{0U,0x20000U,0x7fffff00U,0x80000000U,0xffffff00U})for(unsigned i=0;i<256;++i)for(unsigned count:{0U,1U,16U,64U}){
  request r{count,base+i,0,0};if(wk_scalar_native_invoke(0,&r))return 2;
  std::uint64_t sum=0;for(unsigned j=0;j<count;++j)sum+=oracle(addresses[(r.seed+j*1664525U)&15]);
  if(r.result!=sum)return 3;std::printf("driver,%u,%u,%llu\n",r.seed,count,(unsigned long long)r.result);
 }
}
