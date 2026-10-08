/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");

SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed;
 unsigned char source[40],destination[40];
 for(unsigned i=0;i<40;++i) {
  source[i]=(seed*17+i*23)^(seed>>(i&7));destination[i]=0xa5;
 }
 unsigned char *from=source+4,*to=destination+4;
 unsigned long count=(seed&31)>>2;
 unsigned char tail=seed&3,zero=0;
 unsigned long pattern=((unsigned long)seed<<32)^0x195b7f35a9e10c67UL;
 if(request->function) {
  if(seed&128) {
   count=seed&3;
   asm volatile("testq %0,%0; rep stosq" : "+c"(count),"+D"(to),"=@ccz"(zero)
    : "a"(pattern) : "memory");
  } else {
   asm volatile("rep movsl; testb $2,%4; je 1f; movsw; 1: testb $1,%4; je 2f; movsb; 2:"
    : "+c"(count),"+D"(to),"+S"(from),"=@ccz"(zero) : "q"(tail) : "memory");
  }
 } else {
  switch(seed&7) {
  case 0: asm volatile("movsb" : "+D"(to),"+S"(from) : : "memory");break;
  case 1: asm volatile("movsw" : "+D"(to),"+S"(from) : : "memory");break;
  case 2: asm volatile("movsl" : "+D"(to),"+S"(from) : : "memory");break;
  case 3: asm volatile("movsq" : "+D"(to),"+S"(from) : : "memory");break;
  case 4: asm volatile("stosb" : "+D"(to) : "a"((unsigned char)pattern) : "memory");break;
  case 5: asm volatile("stosw" : "+D"(to) : "a"((unsigned short)pattern) : "memory");break;
  case 6: asm volatile("stosl" : "+D"(to) : "a"((unsigned)pattern) : "memory");break;
  default: asm volatile("stosq" : "+D"(to) : "a"(pattern) : "memory");break;
  }
 }
 unsigned long digest=0,unchanged=0;
 for(unsigned i=0;i<40;++i) {
  digest=digest*257+destination[i];unchanged=unchanged*257+source[i];
 }
 closure_answer.values[0]=digest;closure_answer.values[1]=unchanged;
 closure_answer.values[2]=(to-(destination+4))|((unsigned long)(from-(source+4))<<8);
 closure_answer.values[3]=count|((unsigned long)zero<<32);
 closure_answer.result=0;closure_answer.untouched=0;return 0;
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
