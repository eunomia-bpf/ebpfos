// SPDX-License-Identifier: GPL-2.0-only
#include <array>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <initializer_list>
struct request {std::uint32_t count,seed;std::uint64_t result,elapsed;};
extern "C" int wk_scalar_native_invoke(unsigned,request *);
extern "C" void vm_stat_account(void *,std::uint64_t,std::int64_t);
extern "C" unsigned long long wk_native_clock(){return 0;}
static constexpr unsigned flags[]={0,1,2,3,4,5,6,7,8,9,10,11,12,13,259,263};
static constexpr int pages[]={-256,-1,0,1,2,16,64,256};
static constexpr unsigned offsets[]={296,320,328,336};
static std::array<std::uint64_t,4> initial(std::uint32_t seed){return {1048576+(seed&65535),8192+((seed>>18)&1023),4096+((seed>>8)&1023),2048+((seed>>3)&255)};}
static auto updated(std::uint32_t seed){
 auto values=initial(seed);auto flag=flags[seed&15];auto delta=pages[(seed>>4)&7];values[0]+=delta;
 if((flag&262)==4)values[2]+=delta;else if(flag&256)values[3]+=delta;else if((flag&10)==2)values[1]+=delta;
 return values;
}
static std::uint64_t hash(const std::array<std::uint64_t,4>&values){std::uint64_t result=0;for(auto value:values)result=(result*1099511628211ULL)^value;return result;}
int main(){
 std::puts("kind,seed,count,result,unchanged");
 for(unsigned seed=0;seed<128;++seed){
  alignas(64)std::array<unsigned char,1216> object{};auto values=initial(seed),after=updated(seed);
  for(unsigned i=0;i<4;++i)std::memcpy(object.data()+offsets[i],&values[i],8);
  auto wanted=object;for(unsigned i=0;i<4;++i)std::memcpy(wanted.data()+offsets[i],&after[i],8);
  vm_stat_account(object.data(),flags[seed&15],pages[(seed>>4)&7]);if(object!=wanted)return 1;
  std::printf("boundary,%u,1,%llu,1\n",seed,(unsigned long long)hash(after));
 }
 for(unsigned base:{0U,0x20000U,0x7fffff00U,0x80000000U,0xffffff00U})for(unsigned i=0;i<256;++i)for(unsigned count:{0U,1U,16U,64U}){
  request input{count,base+i,0,0};if(wk_scalar_native_invoke(0,&input))return 2;
  std::uint64_t sum=0;for(unsigned j=0;j<count;++j)sum+=hash(updated(input.seed+j*1664525U));
  if(input.result!=sum)return 3;
  std::printf("driver,%u,%u,%llu,1\n",input.seed,count,(unsigned long long)input.result);
 }
}
