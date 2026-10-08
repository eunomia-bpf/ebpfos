/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[64];};
struct answer closure_answer SEC(".bss.answer");
static unsigned char source_a[64],source_b[64],expected[512],next_shuffle[32];
static unsigned long output[68];
extern void avx2_shuffle(const void *,const void *,void *);
extern void avx2_state(const void *,const void *,void *,unsigned long,unsigned long);
static unsigned long word(const unsigned char *p,unsigned bytes) {
 unsigned long value=0;for(unsigned i=0;i<bytes;++i)value|=(unsigned long)p[i]<<(i*8);return value;
}
static void put(unsigned offset,unsigned long value,unsigned bytes) {
 for(unsigned i=0;i<bytes;++i)expected[offset+i]=(unsigned char)(value>>(i*8));
}
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511,mode=request->function&1,offset=seed&15;
 unsigned long value=seed==0?0:seed==1?~0UL:seed==2?1UL<<63:seed*0x9e3779b97f4a7c15UL;
 for(unsigned i=0;i<64;++i) {
  source_a[i]=(unsigned char)((seed*13+i*29)^(i*7));
  source_b[i]=(unsigned char)((seed*23+i*17)^(seed>>2));output[i]=0xa5a5a5a5a5a5a5a5UL;
 }
 for(unsigned i=64;i<68;++i)output[i]=0xa5a5a5a5a5a5a5a5UL;
 const unsigned char *a=source_a+offset,*b=source_b+offset;
 for(unsigned i=0;i<32;++i) {
  expected[i]=b[i]&128?0:a[(i/16)*16+(b[i]&15)];
  unsigned index=17+(i%16);expected[32+i]=mode || index>=32?0:a[(i/16)*16+index-16];
  expected[64+i]=mode?0:(i<16?a[16+i]:b[i]);
  unsigned shuffle=(i/16)*16+(3-(i%16)/4)*4+i%4;
  expected[96+i]=a[shuffle];
  expected[320+i]=a[i]|b[i];expected[352+i]=a[i]^b[i];
  expected[384+i]=i<16?a[(((0xb1>>((i/4)*2))&3)*4)+i%4]:0;
 }
 for(unsigned i=0;i<32;++i) {
  unsigned mask=expected[i];
  expected[448+i]=mask&128?0:a[(i/16)*16+(mask&15)];
 }
 for(unsigned round=0;round<10;++round) {
  for(unsigned i=0;i<32;++i)
   next_shuffle[i]=b[i]&128?0:expected[(round?480:448)+(i/16)*16+(b[i]&15)];
  for(unsigned i=0;i<32;++i)expected[480+i]=next_shuffle[i];
 }
 for(unsigned i=0;i<8;++i) {
  unsigned x=(unsigned)word(a+i*4,4),y=(unsigned)word(b+i*4,4);
  put(128+i*4,mode?0:x<<31,4);put(160+i*4,mode?0:x>>31,4);
  put(256+i*4,x+y,4);put(288+i*4,x+y,4);
 }
 for(unsigned i=0;i<4;++i) {
  unsigned long x=word(a+i*8,8);
  put(192+i*8,mode?0:x<<63,8);put(224+i*8,mode?0:x>>63,8);
 }
 put(416,(value>>17)|(value<<47),8);
 unsigned low=(unsigned)value;put(424,(low>>31)|(low<<1),8);
 put(432,1UL|(value==0?4UL:0UL)|((long)value<0?8UL:0UL),8);put(440,value,8);
 put(32,word(a+28,4),4);
 avx2_state(a,b,output,value,mode);
 avx2_shuffle(a,b,output);
 closure_answer.result=0;closure_answer.untouched=0;
 for(unsigned i=0;i<64;++i)closure_answer.result|=output[i]!=word(expected+i*8,8);
 for(unsigned i=64;i<68;++i)closure_answer.untouched|=output[i]!=0xa5a5a5a5a5a5a5a5UL;
 for(unsigned i=0;i<64;++i) {
  closure_answer.values[i]=output[i];
  closure_answer.untouched|=source_a[i]!=(unsigned char)((seed*13+i*29)^(i*7));
  closure_answer.untouched|=source_b[i]!=(unsigned char)((seed*23+i*17)^(seed>>2));
 }
 return 0;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
int main(void) {
 for(unsigned function=0;function<2;++function)for(unsigned seed=0;seed<512;++seed) {
  struct request request={function,seed};write_closure_driver(&request);
  printf("CASE %u %u %d %u",function,seed,closure_answer.result,closure_answer.untouched);
  for(unsigned i=0;i<64;++i)printf(" %lu",closure_answer.values[i]);puts("");
  if(closure_answer.result || closure_answer.untouched)return 1;
 }
 return 0;
}
#endif
