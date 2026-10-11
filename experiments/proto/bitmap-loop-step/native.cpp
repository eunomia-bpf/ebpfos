// SPDX-License-Identifier: GPL-2.0-only
// Execute the compiled source and compiled cuts; pending never means completion.
#include <cstdint>
#include <cstdio>
#include <cstring>
extern "C" uint32_t saved_bitmap_original(uint32_t,const uint64_t *);
extern "C" uint64_t saved_bitmap_1(uint32_t,const uint64_t *,uint32_t,uint32_t);
extern "C" uint64_t saved_bitmap_4(uint32_t,const uint64_t *,uint32_t,uint32_t);
extern "C" uint64_t saved_bitmap_16(uint32_t,const uint64_t *,uint32_t,uint32_t);
using Step=uint64_t (*)(uint32_t,const uint64_t *,uint32_t,uint32_t);
struct Cursor {uint32_t index,sum;};
struct Answer {uint32_t value,calls,pending,maximum_index,limited;};
static Answer complete(Step step,uint32_t bits,const uint64_t *tail,unsigned wrong=0,Cursor initial={}) {
 Cursor slots[2]{initial,{}};unsigned active=0;Answer out{};
 for(unsigned n=0;n<97;n++) {
  Cursor &state=slots[active];uint64_t result=step(bits,tail,state.index,state.sum);out.calls++;
  if(result>>63){out.value=uint32_t(result);return out;}
  out.pending++;Cursor next{uint32_t(result>>32),uint32_t(result)};
  if(next.index>out.maximum_index)out.maximum_index=next.index;
  if(wrong==1)next.sum=0;if(wrong==2)next.index=0;
  // Carry only scalar values across a new address; erase the abandoned copy.
  std::memcpy(&slots[active^1],&next,sizeof(next));std::memset(&slots[active],0xa5,sizeof(Cursor));active^=1;
 }
 out.limited=1;return out;
}
static uint64_t random_word(uint64_t &s){s^=s<<13;s^=s>>7;s^=s<<17;return s;}
int main() {
 unsigned bad=0,wrong_sum=0,wrong_index=0;uint64_t pending=0;
 std::puts("case_id,bits,pattern,null_tail,source,oracle,step1,calls1,pending1,step4,calls4,pending4,step16,calls16,pending16,max_index,reset_sum,reset_sum_bad,reset_index_limited,bad");
 for(unsigned i=0;i<8197;i++) {
  bool missing=i>=8192;unsigned null_bits[]={0,1,64,4096,0xffffffffu};
  uint32_t bits=missing?null_bits[i-8192]:i<4097?i:(i*977u)%4097,pattern=i%16;
  uint64_t bitmap[65],seed=0x9e3779b97f4a7c15ULL^(uint64_t(i+1)*0x100000001b3ULL);
  for(unsigned j=0;j<65;j++) {
   uint64_t r=random_word(seed);bitmap[j]=pattern==0?0:pattern==1?~0ULL:
    pattern==2?0xaaaaaaaaaaaaaaaaULL:pattern==3?0x5555555555555555ULL:
    pattern==4?1ULL<<((i+j)%64):pattern==5?~(1ULL<<((i+j)%64)):r;
  }
  uint64_t encoded[]={reinterpret_cast<uintptr_t>(bitmap)};const uint64_t *tail=missing?nullptr:encoded;
  unsigned oracle=0;if(!missing)for(unsigned bit=0;bit<bits;bit++)oracle+=(bitmap[bit/64]>>(bit%64))&1;
  auto source=saved_bitmap_original(bits,tail);
  auto a=complete(saved_bitmap_1,bits,tail),b=complete(saved_bitmap_4,bits,tail),c=complete(saved_bitmap_16,bits,tail);
  auto lose_sum=complete(saved_bitmap_1,bits,tail,1),lose_index=complete(saved_bitmap_1,bits,tail,2);
  unsigned mismatch=source!=oracle || a.value!=oracle || b.value!=oracle || c.value!=oracle || a.limited || b.limited || c.limited;
  unsigned sum_bad=lose_sum.value!=oracle || lose_sum.limited;bad+=mismatch;wrong_sum+=sum_bad;wrong_index+=lose_index.limited;
  pending+=a.pending+b.pending+c.pending;
  std::printf("%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u\n",
   i,bits,pattern,missing,source,oracle,a.value,a.calls,a.pending,b.value,b.calls,b.pending,c.value,c.calls,c.pending,
   a.maximum_index,lose_sum.value,sum_bad,lose_index.limited,mismatch);
 }
 FILE *snap=std::fopen("/output/argument-record.csv","w");if(!snap)return 2;
 std::fputs("case_id,bits,initial_ones,source,first_sum,first_index,reread_tail,frozen_tail,reread_bad,frozen_bad,bad\n",snap);
 unsigned lengths[]={128,129,255,512,1024,4096},record_bad=0,id=0;
 for(unsigned bits:lengths)for(unsigned ones=0;ones<2;ones++) {
  uint64_t a_words[65],b_words[65];
  for(unsigned j=0;j<65;j++){a_words[j]=ones?~0ULL:0;b_words[j]=ones?0:~0ULL;}
  uint64_t live[]={reinterpret_cast<uintptr_t>(a_words)},frozen[]={live[0]};
  auto source=saved_bitmap_original(bits,live);auto first=saved_bitmap_1(bits,live,0,0);
  unsigned error=bool(first>>63);Cursor state{uint32_t(first>>32),uint32_t(first)};
  live[0]=reinterpret_cast<uintptr_t>(b_words);
  auto reread=complete(saved_bitmap_1,bits,live,0,state),kept=complete(saved_bitmap_1,bits,frozen,0,state);
  unsigned reread_bad=reread.value!=source || reread.limited,frozen_bad=kept.value!=source || kept.limited;
  error|=frozen_bad || !reread_bad;record_bad+=error;
  std::fprintf(snap,"%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u\n",id++,bits,ones,source,state.sum,state.index,
   reread.value,kept.value,reread_bad,frozen_bad,error);
 }
 std::fclose(snap);bad+=record_bad;
 std::fprintf(stderr,"argument_record_cases=12 reread_bad=12 frozen_bad=%u\n",record_bad);
 std::fprintf(stderr,"cases=8197 quanta=3 bad=%u pending=%llu reset_sum_bad=%u reset_index_limited=%u cursor_bytes=%zu\n",
  bad,(unsigned long long)pending,wrong_sum,wrong_index,sizeof(Cursor));return bad?1:0;
}
