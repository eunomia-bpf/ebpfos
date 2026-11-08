/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");
static struct {unsigned long before;unsigned char bytes[16];unsigned long after;}
 state SEC(".data.words")={0xa53c7812fedcba09UL,
   {1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16},0xdeadbeef01234567UL};

/* Each operand is a constant byte address in the initialized array. There
 * is no full-word read or pointer-argument span to supply another proof. */
#define CHANGE(offset,constraint) do { \
 unsigned char *byte=&state.bytes[offset]; \
 _Bool sign_or,zero_and,sign_xor; \
 asm volatile("lock orb %b2,%1" : "=@ccs"(sign_or),"+m"(*byte) : constraint((unsigned long)mask) : "memory"); \
 asm volatile("lock andb %b2,%0" : "+m"(*byte),"=@ccz"(zero_and) : constraint((unsigned long)keep)); \
 asm volatile("lock; xorb %b2,%1" : "=@ccs"(sign_xor),"+m"(*byte) : constraint((unsigned long)flip)); \
 flags=sign_or|((unsigned)zero_and<<1)|((unsigned)sign_xor<<2); \
} while(0)
#define CASES(constraint) \
 case 0:CHANGE(0,constraint);break;case 1:CHANGE(1,constraint);break; \
 case 2:CHANGE(2,constraint);break;case 3:CHANGE(3,constraint);break; \
 case 4:CHANGE(4,constraint);break;case 5:CHANGE(5,constraint);break; \
 case 6:CHANGE(6,constraint);break;case 7:CHANGE(7,constraint);break; \
 case 8:CHANGE(8,constraint);break;case 9:CHANGE(9,constraint);break; \
 case 10:CHANGE(10,constraint);break;case 11:CHANGE(11,constraint);break; \
 case 12:CHANGE(12,constraint);break;case 13:CHANGE(13,constraint);break; \
 case 14:CHANGE(14,constraint);break;case 15:CHANGE(15,constraint);break;

SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511,index=seed&15,flags=0;
 for(unsigned i=0;i<16;++i)state.bytes[i]=(unsigned char)(seed*37U+i*19U);
 unsigned char mask=(unsigned char)(seed*11U^(seed>>3));
 unsigned char keep=(unsigned char)~(seed*7U),flip=(unsigned char)(seed*3U+1);
 if(request->function) {
  mask=0x80;keep=0x7f;flip=0xff;
  switch(index) {CASES("iq")}
 } else {switch(index) {CASES("q")}}
 unsigned byte=(unsigned char)(seed*37U+index*19U);
 unsigned expected_flags=((byte|mask)>>7)|((((byte|mask)&keep)==0)<<1)|
     (((((byte|mask)&keep)^flip)>>7)<<2);
 unsigned expected=((byte|mask)&keep)^flip;
 unsigned bad=flags!=expected_flags;
 unsigned long low=0,high=0;
 for(unsigned i=0;i<16;++i) {
  bad|=state.bytes[i]!=(i==index?expected:(unsigned char)(seed*37U+i*19U));
  if(i<8)low|=(unsigned long)state.bytes[i]<<(i*8);
  else high|=(unsigned long)state.bytes[i]<<((i-8)*8);
 }
 closure_answer.result=flags;
 closure_answer.untouched=bad || state.before!=0xa53c7812fedcba09UL || state.after!=0xdeadbeef01234567UL;
 closure_answer.values[0]=low;closure_answer.values[1]=high;
 closure_answer.values[2]=state.before;closure_answer.values[3]=state.after;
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
