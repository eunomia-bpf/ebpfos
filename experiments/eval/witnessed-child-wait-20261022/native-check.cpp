// SPDX-License-Identifier: GPL-2.0-only
#include <array>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <initializer_list>
struct Request{uint32_t count,seed;uint64_t result,elapsed;};
extern "C" int wk_scalar_native_invoke(unsigned,Request *);
extern "C" bool pid_child_should_wake(const void *,const void *);
extern "C" uint64_t wk_native_clock(){return 0;}
struct Fixture{alignas(64)std::array<unsigned char,88> wait{};alignas(64)std::array<std::array<unsigned char,2368>,2> tasks{};alignas(64)std::array<unsigned char,720> signal{};alignas(64)std::array<std::array<unsigned char,128>,2> pids{};};
static void pointer(void *p,unsigned offset,void *value){std::memcpy(static_cast<unsigned char *>(p)+offset,&value,8);}
static void word(void *p,unsigned offset,uint32_t value){std::memcpy(static_cast<unsigned char *>(p)+offset,&value,4);}
static unsigned expected(uint32_t seed){return (seed%5==4||!((seed/5)&1))&&(!((seed/10)&1)||!((seed/20)&1));}
int main(){
 for(unsigned seed=0;seed<4096;++seed){Fixture f;word(f.wait.data(),0,seed%5);word(f.wait.data(),4,((seed/10)&1)?0x20000000:0);pointer(f.wait.data(),8,f.pids[(seed/5)&1].data());pointer(f.wait.data(),48,f.tasks[((seed/20)&1)?0:1].data());pointer(f.tasks[0].data(),1120,f.tasks[1].data());pointer(f.tasks[0].data(),1200,f.pids[0].data());pointer(f.tasks[0].data(),1488,f.signal.data());for(unsigned i=0;i<4;++i)pointer(f.signal.data(),136+8*i,f.pids[0].data());auto before=f;if(pid_child_should_wake(f.wait.data(),f.tasks[0].data())!=expected(seed)||std::memcmp(&f,&before,sizeof(f))){std::fprintf(stderr,"direct seed=%u\n",seed);return 1;}}
 uint64_t calls=0;unsigned checked=0;
 for(unsigned seed=0;seed<4096;++seed)for(unsigned count:{0U,1U,4U,16U,64U}){Request r{count,seed,~uint64_t(0),~uint64_t(0)};uint64_t sum=0;for(unsigned i=0;i<count;++i)sum+=expected(seed+i*1664525U);if(wk_scalar_native_invoke(0,&r)||r.result!=sum||r.elapsed){std::fprintf(stderr,"driver seed=%u,count=%u\n",seed,count);return 2;}++checked;calls+=count;}
 Request invalid{16385,0,0,0};if(wk_scalar_native_invoke(0,&invalid)!=-22)return 3;
 std::printf("checked_requests,source_calls,direct_source_calls,seed_values,input_classes,full_objects_unchanged,rejected_invalid_count\n%u,%llu,4096,4096,40,1,1\n",checked,(unsigned long long)calls);
}
