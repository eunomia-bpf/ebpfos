/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");
unsigned char load_buffer[128] SEC(".bss.buffer");
extern unsigned long shared_load8(unsigned char *,unsigned long);
extern unsigned long shared_load16(unsigned char *,unsigned long);
extern unsigned long shared_load32(unsigned char *,unsigned long);
extern unsigned long shared_load64(unsigned char *,unsigned long);
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511,offset=seed&7,width=1U<<((seed>>3)&3);
 for(unsigned i=0;i<128;++i) load_buffer[i]=(unsigned char)(seed*17+i*13);
 unsigned char *p=load_buffer+offset;
 unsigned long addend=request->function ? 0 : seed*0x9e3779b97f4a7c15UL+1;
 unsigned long actual;
 if(width==1) actual=shared_load8(p,addend);
 else if(width==2) actual=shared_load16(p,addend);
 else if(width==4) actual=shared_load32(p,addend);
 else actual=shared_load64(p,addend);
 unsigned long loaded=0;
 for(unsigned i=0;i<8;++i) if(i<width) loaded|=(unsigned long)p[i]<<(i*8);
 unsigned long expected=addend ? loaded+addend+1 : (unsigned long)-14;
 closure_answer.result=actual!=expected;
 closure_answer.untouched=0;
 unsigned long hash=0;
 for(unsigned i=0;i<128;++i) {
  closure_answer.untouched|=load_buffer[i]!=(unsigned char)(seed*17+i*13);
  hash=hash*131+load_buffer[i];
 }
 closure_answer.values[0]=actual;
 closure_answer.values[1]=expected;
 closure_answer.values[2]=loaded;
 closure_answer.values[3]=hash;
 return 0;
}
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
