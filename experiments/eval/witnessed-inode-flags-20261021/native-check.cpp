// SPDX-License-Identifier: GPL-2.0-only
#include <array>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <initializer_list>
struct request {std::uint32_t count,seed;std::uint64_t result,elapsed;};
extern "C" int wk_scalar_native_invoke(unsigned,request *);
extern "C" unsigned d_flags_for_inode(void *);
extern "C" unsigned long long wk_native_clock(){return 0;}
static constexpr unsigned modes[]={0100000,0040000,0010000,0020000,0060000,0140000,0100644,0040755};
static std::uint64_t expected(std::uint32_t seed){
 unsigned mode=modes[seed&7]&0170000,flags=(seed>>1)&4;
 unsigned result=mode==0040000?1572864:mode==0100000?2097152:2621440;
 if(mode!=0040000)flags|=4;
 if((seed>>3)&2048)result|=65536;
 return result|(std::uint64_t(flags)<<32);
}
int main(){
 std::puts("kind,seed,count,result,after_flags,unchanged");
 if(d_flags_for_inode(nullptr))return 1;
 std::puts("null,0,0,0,0,1");
 for(unsigned kind=0;kind<8;++kind)for(unsigned cache:{0U,4U})for(unsigned automount:{0U,2048U}){
  alignas(64)std::array<unsigned char,2048> inode{};alignas(64)std::array<unsigned char,512> ops{};
  std::uint16_t mode=modes[kind],flags=cache;std::uint32_t inodeFlags=automount;void *table=ops.data();
  std::memcpy(inode.data(),&mode,2);std::memcpy(inode.data()+2,&flags,2);std::memcpy(inode.data()+4,&inodeFlags,4);std::memcpy(inode.data()+16,&table,8);
  auto wanted=inode;unsigned result=d_flags_for_inode(inode.data());std::memcpy(&flags,inode.data()+2,2);
  unsigned seed=kind|(cache<<1)|(automount<<3);auto observed=result|(std::uint64_t(flags)<<32);
  std::memcpy(wanted.data()+2,&flags,2);bool unchanged=inode==wanted&&ops==std::array<unsigned char,512>{};
  if(observed!=expected(seed)||!unchanged)return 2;
  std::printf("boundary,%u,1,%llu,%u,1\n",seed,(unsigned long long)observed,flags);
 }
 for(unsigned base:{0U,0x20000U,0x7fffff00U,0x80000000U,0xffffff00U})for(unsigned i=0;i<256;++i)for(unsigned count:{0U,1U,16U,64U}){
  request input{count,base+i,0,0};if(wk_scalar_native_invoke(0,&input))return 3;
  std::uint64_t sum=0;for(unsigned j=0;j<count;++j)sum+=expected(input.seed+j*1664525U);
  if(input.result!=sum)return 4;
  std::printf("driver,%u,%u,%llu,0,1\n",input.seed,count,(unsigned long long)input.result);
 }
}
