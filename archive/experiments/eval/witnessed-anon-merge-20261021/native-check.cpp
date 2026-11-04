// SPDX-License-Identifier: GPL-2.0-only
#include <array>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <initializer_list>
struct request {std::uint32_t count,seed;std::uint64_t result,elapsed;};
extern "C" int wk_scalar_native_invoke(unsigned,request *);
extern "C" bool is_mergeable_anon_vma(void *,bool);
extern "C" unsigned long long wk_native_clock(){return 0;}
struct node {void *next,*prev;};
struct fixture {
 alignas(64)std::array<unsigned char,136> merge{};
 alignas(64)std::array<std::array<unsigned char,192>,4> vma{};
 alignas(64)std::array<std::array<unsigned char,88>,2> identities{};
 alignas(64)std::array<node,8> nodes{};
};
static unsigned target(std::uint32_t seed){return (((seed>>1)&3)%3+(seed&1))%3;}
static bool expected(std::uint32_t seed){
 unsigned tgt=target(seed),src=((seed>>3)&3)%3,copy=((seed>>9)&3)%3;
 if(!tgt&&src)return !((seed&32)&&(seed&256))&&!((seed&64)&&copy&&(seed&2048));
 if(tgt&&!src)return !(seed&128);
 return src==tgt;
}
static void store(void *object,unsigned offset,void *value){std::memcpy(static_cast<unsigned char *>(object)+offset,&value,sizeof(value));}
static void initialize(fixture &f,std::uint32_t seed){
 auto identity=[&](unsigned code)->void *{return code?f.identities[code-1].data():nullptr;};
 unsigned original=((seed>>1)&3)%3,src=((seed>>3)&3)%3,copied=((seed>>9)&3)%3;
 const unsigned codes[]={original,(original+1)%3,src,copied},shifts[]={7,7,8,11};
 for(unsigned i=0;i<4;++i){
  void *head=f.vma[i].data()+48;auto *first=&f.nodes[2*i],*second=&f.nodes[2*i+1];bool single=!((seed>>shifts[i])&1);
  store(f.vma[i].data(),64,identity(codes[i]));store(head,0,codes[i]?static_cast<void *>(first):head);store(head,8,codes[i]?single?static_cast<void *>(first):static_cast<void *>(second):head);
  *first={single?head:static_cast<void *>(second),head};*second={head,first};
 }
 store(f.merge.data(),16,f.vma[0].data());store(f.merge.data(),24,(seed&32)?f.vma[2].data():nullptr);store(f.merge.data(),32,f.vma[1].data());store(f.merge.data(),88,identity(src));store(f.merge.data(),120,(seed&64)?f.vma[3].data():nullptr);
}
static bool coherent(const fixture &f,std::uint32_t seed){
 for(unsigned i=0;i<4;++i){
  const void *head=f.vma[i].data()+48;void *current;std::memcpy(&current,head,8);const void *previous=head;unsigned count=0;
  while(current!=head){if(++count>2)return false;auto *n=static_cast<const node *>(current);if(n->prev!=previous)return false;previous=current;current=n->next;}
  void *last;std::memcpy(&last,static_cast<const unsigned char *>(head)+8,8);if(last!=previous)return false;
 }
 return f.merge.size()==136&&f.vma[0].size()==192&&target(seed)<3;
}
int main(){
 std::puts("kind,seed,count,result,unchanged");
 for(unsigned seed=0;seed<4096;++seed){
  fixture f;initialize(f,seed);if(!coherent(f,seed))return 1;auto before=f;bool result=is_mergeable_anon_vma(f.merge.data(),seed&1);
  bool unchanged=f.merge==before.merge&&f.vma==before.vma&&f.identities==before.identities&&!std::memcmp(f.nodes.data(),before.nodes.data(),sizeof(f.nodes));
  if(result!=expected(seed)||!unchanged)return 2;
  std::printf("boundary,%u,1,%u,1\n",seed,unsigned(result));
 }
 for(unsigned base:{0U,0x20000U,0x7fffff00U,0x80000000U,0xffffff00U})for(unsigned i=0;i<256;++i)for(unsigned count:{0U,1U,16U,64U}){
  request r{count,base+i,0,0};if(wk_scalar_native_invoke(0,&r))return 3;std::uint64_t sum=0;for(unsigned j=0;j<count;++j)sum+=expected(r.seed+j*1664525U);
  if(r.result!=sum)return 4;std::printf("driver,%u,%u,%llu,1\n",r.seed,count,(unsigned long long)r.result);
 }
}
