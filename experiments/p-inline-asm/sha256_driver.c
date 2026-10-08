/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");
static unsigned char left[64],right[64],message[64],output[48];
extern unsigned sha256_state(const void *,const void *,const void *,void *,unsigned,unsigned);
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511,offset=seed&15;
 for(unsigned i=0;i<64;++i) {
  left[i]=(unsigned char)(seed*13+i*29);right[i]=(unsigned char)(seed*23+i*17);
  message[i]=(unsigned char)((seed*47+i*31)^(seed>>2));
 }
 for(unsigned i=0;i<48;++i)output[i]=0xa5;
 unsigned flag=seed%5==0?0:seed%5==1?16:seed%5==2?17:seed%5==3?18:~0U;
 closure_answer.result=sha256_state(left+offset,right+offset,message+offset,output,request->function&1,flag);
 closure_answer.untouched=0;
 for(unsigned word=0;word<4;++word) {
  unsigned long value=0;for(unsigned i=0;i<8;++i)value|=(unsigned long)output[word*8+i]<<(i*8);
  closure_answer.values[word]=value;
 }
 for(unsigned i=32;i<48;++i)closure_answer.untouched|=output[i]!=0xa5;
 for(unsigned i=0;i<64;++i) {
  closure_answer.untouched|=left[i]!=(unsigned char)(seed*13+i*29);
  closure_answer.untouched|=right[i]!=(unsigned char)(seed*23+i*17);
  closure_answer.untouched|=message[i]!=(unsigned char)((seed*47+i*31)^(seed>>2));
 }
 return 0;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
int main(void) {
 for(unsigned function=0;function<2;++function)for(unsigned seed=0;seed<512;++seed) {
  struct request request={function,seed};write_closure_driver(&request);
  printf("CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,closure_answer.result,
   closure_answer.untouched,closure_answer.values[0],closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
 }
 return 0;
}
#endif
