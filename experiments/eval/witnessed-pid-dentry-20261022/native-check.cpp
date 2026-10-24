// SPDX-License-Identifier: GPL-2.0-only
#include <array>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <initializer_list>
struct Request {uint32_t count,seed;uint64_t result,elapsed;};
extern "C" int wk_scalar_native_invoke(unsigned,Request *);
extern "C" int pid_delete_dentry(const void *);
extern "C" uint64_t wk_native_clock(){return 0;}
struct Fixture {
 alignas(64)std::array<std::array<unsigned char,192>,2> dentries{};
 alignas(64)std::array<std::array<unsigned char,576>,2> inodes{};
 alignas(64)std::array<std::array<unsigned char,128>,2> pids{};
 alignas(64)std::array<std::array<unsigned char,16>,2> identities{};
};
static void pointer(void *p,unsigned offset,void *value){std::memcpy(static_cast<unsigned char *>(p)+offset,&value,8);}
static unsigned expected(uint32_t seed){return (seed&((seed&2)?4:1))==0;}
int main(){
 for(unsigned seed=0;seed<4096;++seed){
  Fixture f;
  for(unsigned i=0;i<2;++i){pointer(f.dentries[i].data(),48,f.inodes[i].data()+72);pointer(f.inodes[i].data(),0,f.pids[i].data());pointer(f.pids[i].data(),48,(seed&(i?4:1))?f.identities[i].data():nullptr);}
  auto before=f;unsigned result=pid_delete_dentry(f.dentries[(seed>>1)&1].data());
  if(result!=expected(seed)||std::memcmp(&f,&before,sizeof(f))){std::fprintf(stderr,"direct seed=%u\n",seed);return 1;}
 }
 uint64_t calls=0;unsigned checked=0;
 for(unsigned seed=0;seed<4096;++seed)for(unsigned count:{0U,1U,4U,16U,64U}){
  Request r{count,seed,~uint64_t(0),~uint64_t(0)};uint64_t sum=0;
  for(unsigned i=0;i<count;++i)sum+=expected(seed+i*1664525U);
  if(wk_scalar_native_invoke(0,&r)||r.result!=sum||r.elapsed){std::fprintf(stderr,"driver seed=%u,count=%u\n",seed,count);return 2;}
  ++checked;calls+=count;
 }
 Request invalid{16385,0,0,0};if(wk_scalar_native_invoke(0,&invalid)!=-22)return 3;
 std::printf("checked_requests,source_calls,direct_source_calls,seed_values,input_classes,full_objects_unchanged,rejected_invalid_count\n%u,%llu,4096,4096,8,1,1\n",checked,(unsigned long long)calls);
}
