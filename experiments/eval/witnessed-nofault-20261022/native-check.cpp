// SPDX-License-Identifier: GPL-2.0-only
#include <array>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <initializer_list>
struct Request{uint32_t count,seed;uint64_t result,elapsed;};
extern "C" int wk_scalar_native_invoke(unsigned,Request *);
extern "C" bool copy_from_kernel_nofault_allowed(const void *,unsigned long);
extern "C" uint64_t wk_native_clock(){return 0;}
static constexpr uint64_t addresses[]={0,1,0x1000,0x7fffffffefffULL,0x7ffffffff000ULL,0x7fffffffffffULL,0x800000000000ULL,0x800000000001ULL,
 0xffffffffffffULL,0x1000000000000ULL,0xffffffffffefffULL,0xfffffffffff000ULL,0xffffffffffffffULL,0x100000000000000ULL,0x100000000000001ULL,0x7fffffffffffffffULL,
 0x8000000000000000ULL,0xfeffffffffffffffULL,0xff00000000000000ULL,0xff7fffffffffffffULL,0xff80000000000000ULL,0xffff000000000000ULL,0xffff7fffffffffffULL,0xffff800000000000ULL,
 0xffffffffff5fffffULL,0xffffffffff600000ULL,0xffffffffff600001ULL,0xffffffffff600fffULL,0xffffffffff601000ULL,0xffffffffffffffffULL,0xffffffff80000000ULL,0xffffffff00000000ULL};
static unsigned expected(uint32_t seed){auto a=addresses[seed&31];return a>=0x800000000000ULL&&(a&~uint64_t(4095))!=0xffffffffff600000ULL;}
int main(){
 for(uint32_t seed=0;seed<4096;++seed)if(copy_from_kernel_nofault_allowed(reinterpret_cast<const void *>(addresses[seed&31]),(seed>>5)&31)!=expected(seed)){std::fprintf(stderr,"direct seed=%u\n",seed);return 2;}
 uint64_t calls=0;unsigned checked=0;
 for(unsigned seed=0;seed<4096;++seed)for(unsigned count:{0U,1U,4U,16U,64U}){Request r{count,seed,~uint64_t(0),~uint64_t(0)};uint64_t sum=0;for(unsigned i=0;i<count;++i)sum+=expected(seed+i*1664525U);if(wk_scalar_native_invoke(0,&r)||r.result!=sum||r.elapsed){std::fprintf(stderr,"driver seed=%u,count=%u\n",seed,count);return 3;}++checked;calls+=count;}
 Request invalid{16385,0,0,0};if(wk_scalar_native_invoke(0,&invalid)!=-22)return 4;
 std::printf("checked_requests,source_calls,direct_source_calls,seed_values,input_classes,address_values,size_values,rejected_invalid_count\n%u,%llu,4096,4096,1024,32,32,1\n",checked,(unsigned long long)calls);
}
