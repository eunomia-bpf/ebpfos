/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");
extern unsigned long zx16_8(unsigned char *,unsigned long,unsigned long);
extern unsigned long zx32_8(unsigned char *,unsigned long,unsigned long);
extern unsigned long zx32_16(unsigned char *,unsigned long,unsigned long);
extern unsigned long zx64_8(unsigned char *,unsigned long,unsigned long);
extern unsigned long zx64_16(unsigned char *,unsigned long,unsigned long);
#ifdef MOVZX_BOUNDS_BYTES
unsigned char small_source[1] SEC(".bss.buffer");
SEC("syscall") int write_closure_driver(const struct request *request) {
#if MOVZX_BOUNDS_BYTES == 0
 closure_answer.values[0]=zx32_8((void *)0,~0UL,1);
#elif MOVZX_BOUNDS_BYTES == 1
 closure_answer.values[0]=zx32_8(small_source+1,~0UL,1);
#else
 closure_answer.values[0]=zx32_16(small_source,~0UL,1);
#endif
 return 0;
}
#else
unsigned char load_buffer[128] SEC(".bss.buffer");
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511,offset=seed&7,variant=seed%5;
 for(unsigned i=0;i<128;++i) load_buffer[i]=(unsigned char)(seed*17+i*13);
 unsigned char *p=load_buffer+offset;
 unsigned long previous=seed*0x9e3779b97f4a7c15UL+0xfedcba9876543210UL;
 unsigned long addend=request->function ? 0 : seed*0xd6e8feb86659fd93UL+1;
 unsigned long actual;
 if(variant==0) actual=zx16_8(p,previous,addend);
 else if(variant==1) actual=zx32_8(p,previous,addend);
 else if(variant==2) actual=zx32_16(p,previous,addend);
 else if(variant==3) actual=zx64_8(p,previous,addend);
 else actual=zx64_16(p,previous,addend);
 unsigned long loaded=p[0];
 if(variant==2 || variant==4) loaded|=(unsigned long)p[1]<<8;
 unsigned long expected=variant==0 ? (previous&~65535UL)|loaded : loaded;
 expected=addend ? expected+addend+1 : (unsigned long)-14;
 closure_answer.result=actual!=expected;
 closure_answer.untouched=0;
 unsigned long hash=0;
 for(unsigned i=0;i<128;++i) {
  closure_answer.untouched|=load_buffer[i]!=(unsigned char)(seed*17+i*13);
  hash=hash*131+load_buffer[i];
 }
 closure_answer.values[0]=actual;closure_answer.values[1]=expected;
 closure_answer.values[2]=previous;closure_answer.values[3]=hash;
 return 0;
}
#endif
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
int main(void) {
 for(unsigned function=0;function<2;++function) for(unsigned seed=0;seed<512;++seed) {
  struct request request={function,seed};write_closure_driver(&request);
  printf("CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,
   closure_answer.result,closure_answer.untouched,closure_answer.values[0],
   closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
 }
 return 0;
}
#endif
