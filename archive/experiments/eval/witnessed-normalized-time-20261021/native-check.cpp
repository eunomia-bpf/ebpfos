// SPDX-License-Identifier: GPL-2.0-only
#include <cstdint>
#include <cstdio>
#include <vector>
struct timespec64 { std::int64_t tv_sec,tv_nsec; };
struct request { std::uint32_t count,seed; std::uint64_t result,elapsed; };
extern "C" void set_normalized_timespec64(timespec64 *,std::int64_t,std::int64_t);
extern "C" int wk_scalar_native_invoke(unsigned,request *);
extern "C" unsigned long long wk_native_clock(){return 0;}
int main(){
 const std::int64_t samples[]={-3000000001LL,-3000000000LL,-1000000001LL,-1000000000LL,-999999999LL,-1,0,1,999999999LL,1000000000LL,1000000001LL,1999999999LL,2000000000LL,2000000001LL,3000000000LL,3000000001LL};
 std::vector<std::uint32_t> seeds;
 for(unsigned base:{0U,4096U,8176U})for(unsigned i=0;i<16;++i)seeds.push_back(base+i);
 seeds.push_back(0x80000000U);seeds.push_back(0xffffffffU);
 std::puts("kind,seed,count,result,tv_sec,tv_nsec");
 for(auto seed:seeds){
  timespec64 output{};auto sec=std::int64_t(seed&8191U)-4096;
  set_normalized_timespec64(&output,sec,samples[seed&15]);
  std::printf("boundary,%u,1,,%lld,%lld\n",seed,(long long)output.tv_sec,(long long)output.tv_nsec);
  for(unsigned count:{0U,1U,16U,64U}){
   request input{count,seed,0,0};if(wk_scalar_native_invoke(0,&input))return 1;
   std::printf("driver,%u,%u,%llu,,\n",seed,count,(unsigned long long)input.result);
  }
 }
}
