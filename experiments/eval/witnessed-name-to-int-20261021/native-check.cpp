// SPDX-License-Identifier: GPL-2.0-only
#include <array>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <limits>
#include <string>
#include <vector>
struct request {std::uint32_t count,seed;std::uint64_t result,elapsed;};
struct qstr {std::uint32_t hash,len;const char *name;};
extern "C" unsigned name_to_int(const qstr *);
extern "C" int wk_scalar_native_invoke(unsigned,request *);
extern "C" unsigned long long wk_native_clock(){return 0;}
static const std::array<std::uint32_t,32> expected={~0U,0,1,9,10,~0U,~0U,123,4294967279U,~0U,~0U,~0U,~0U,~0U,~0U,~0U,123456789,987654321,1000000000,~0U,2147483647U,2147483648U,~0U,~0U,~0U,~0U,8,15,4294967270U,4294967279U,429496728,429496727};
static unsigned oracle(const std::string &name){
 if(name.empty() || (name.size()>1 && name[0]=='0'))return ~0U;
 std::uint64_t number=0;
 for(unsigned char c:name){if(c<'0'||c>'9')return ~0U;number=number*10+c-'0';if(number>4294967279ULL)return ~0U;}
 return static_cast<unsigned>(number);
}
int main(){
 static_assert(sizeof(qstr)==16);std::puts("kind,seed,count,result,unchanged");
 std::vector<std::string> cases={"","0","1","9","10","01","00","123","4294967279","4294967280","4294967295","4294967296","9999999999","-1","+1","12x3","123456789","987654321","1000000000","0000000001","2147483647","2147483648",std::string("42\0x",4),"1 2","123456789012","999999999999999","8","15","4294967270","4294967279","429496728","429496727"};
 for(unsigned n=1;n<=15;++n)for(char digit='0';digit<='9';++digit)cases.emplace_back(n,digit);
 for(const char *base:{"1","123456789","4294967279","4294967280"}){
  std::string value(base);for(unsigned i=0;i<value.size();++i)for(char bad:{'/',':','x','\0'}){auto changed=value;changed[i]=bad;cases.push_back(changed);}
 }
 for(std::uint64_t n:{0ULL,1ULL,9ULL,10ULL,99ULL,100ULL,999ULL,1000ULL,2147483647ULL,2147483648ULL,4294967278ULL,4294967279ULL,4294967280ULL,4294967295ULL,4294967296ULL})cases.push_back(std::to_string(n));
 for(unsigned i=0;i<cases.size();++i){
  std::array<char,16> name{};std::memcpy(name.data(),cases[i].data(),cases[i].size());qstr q{0x57c0ffeeU,static_cast<unsigned>(cases[i].size()),name.data()};auto before=q;auto bytes=name;unsigned result=name_to_int(&q);if(result!=oracle(cases[i]) || std::memcmp(&before,&q,sizeof(q)) || bytes!=name)return 1;if(i<32 && result!=expected[i])return 2;std::printf("boundary,%u,%zu,%u,1\n",i,cases[i].size(),result);
 }
 for(unsigned base:{0U,0x20000U,0x7fffff00U,0x80000000U,0xffffff00U})for(unsigned i=0;i<256;++i)for(unsigned count:{0U,1U,16U,64U}){
  request r{count,base+i,0,0};if(wk_scalar_native_invoke(0,&r))return 3;std::uint64_t sum=0;for(unsigned j=0;j<count;++j)sum+=expected[(r.seed+j*1664525U)&31];if(r.result!=sum)return 4;std::printf("driver,%u,%u,%llu,1\n",r.seed,count,(unsigned long long)r.result);
 }
}
