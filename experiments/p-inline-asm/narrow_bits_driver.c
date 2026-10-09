/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");
static struct {unsigned long before;unsigned words32[2];unsigned long middle,words64[2],after;}
 state SEC(".data.words")={0xa53c7812fedcba09UL,{0,0},0x0123456789abcdefUL,{0,0},0xdeadbeef01234567UL};
#ifdef NARROW_ATOMIC_WITNESS_DRIVER
/* Only the original atomic accesses establish the initialized scalar word:
 * before a 32-bit update, and after every 64-bit update. No ordinary load
 * in these helpers supplies the byte lifter with a second proof. */
#define READ_BEFORE(pointer) do { \
 if(sizeof(*(pointer))==4) { \
  __atomic_fetch_xor(pointer,~(__typeof__(*(pointer)))0,__ATOMIC_SEQ_CST); \
  __atomic_fetch_xor(pointer,~(__typeof__(*(pointer)))0,__ATOMIC_SEQ_CST); \
 } \
} while(0)
#define READ_AFTER(pointer) do { \
 if(sizeof(*(pointer))==8) { \
  __typeof__(*(pointer)) expected=0; \
  __atomic_compare_exchange_n(pointer,&expected,0,0,__ATOMIC_SEQ_CST,__ATOMIC_SEQ_CST); \
 } \
} while(0)
#elif defined(NARROW_FOLLOWING_DRIVER)
#define READ_AFTER(pointer) ((void)*(volatile __typeof__(*(pointer)) *)(pointer))
#define READ_BEFORE(pointer) ((void)0)
#else
#define READ_AFTER(pointer) ((void)0)
#define READ_BEFORE(pointer) ((void)*(volatile __typeof__(*(pointer)) *)(pointer))
#endif
#define CHANGE(pointer,offset,constraint) do { \
 unsigned char *byte=(unsigned char *)(pointer)+offset; \
 _Bool sign_or,zero_and,sign_xor; \
 asm volatile("lock orb %b2,%1" : "=@ccs"(sign_or),"+m"(*byte) : constraint((unsigned long)mask) : "memory"); READ_AFTER(pointer); \
 asm volatile("lock andb %b2,%0" : "+m"(*byte),"=@ccz"(zero_and) : constraint((unsigned long)keep)); READ_AFTER(pointer); \
 asm volatile("lock; xorb %b2,%1" : "=@ccs"(sign_xor),"+m"(*byte) : constraint((unsigned long)flip)); READ_AFTER(pointer); \
 flags=sign_or|((unsigned)zero_and<<1)|((unsigned)sign_xor<<2); \
} while(0)
#define LOW_BYTES(pointer,constraint) \
 case 0:CHANGE(pointer,0,constraint);break;case 1:CHANGE(pointer,1,constraint);break; \
 case 2:CHANGE(pointer,2,constraint);break;case 3:CHANGE(pointer,3,constraint);break;
#define HIGH_BYTES(pointer,constraint) \
 case 4:CHANGE(pointer,4,constraint);break;case 5:CHANGE(pointer,5,constraint);break; \
 case 6:CHANGE(pointer,6,constraint);break;case 7:CHANGE(pointer,7,constraint);break;
// Keep the ordinary source load inside each helper. Its pointer argument
// carries no added alignment/extent contract; the byte lifter reuses this
// dominating scalar access, then the stock verifier checks both accesses.
__attribute__((noinline)) static unsigned update32(unsigned *pointer,unsigned seed) {
 READ_BEFORE(pointer);
 unsigned flags=0;
 unsigned char mask=(unsigned char)(seed*11U^(seed>>3));
 unsigned char keep=(unsigned char)~(seed*7U),flip=(unsigned char)(seed*3U+1);
 if(seed&8) {
  mask=0x80;keep=0x7f;flip=0xff;
  switch(seed&3) {LOW_BYTES(pointer,"iq")}
 } else {switch(seed&3) {LOW_BYTES(pointer,"q")}}
 return flags;
}
__attribute__((noinline)) static unsigned update64(unsigned long *pointer,unsigned seed) {
 READ_BEFORE(pointer);
 unsigned flags=0;
 unsigned char mask=(unsigned char)(seed*11U^(seed>>3));
 unsigned char keep=(unsigned char)~(seed*7U),flip=(unsigned char)(seed*3U+1);
 if(seed&8) {
  mask=0x80;keep=0x7f;flip=0xff;
  switch(seed&7) {LOW_BYTES(pointer,"iq") HIGH_BYTES(pointer,"iq")}
 } else {switch(seed&7) {LOW_BYTES(pointer,"q") HIGH_BYTES(pointer,"q")}}
 return flags;
}
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511,selected=(seed>>4)&1;
 unsigned long before=seed*0x9e3779b97f4a7c15UL^0x517cc1b7837feeadUL;
 unsigned long other=seed*0x71a5b309837feeadUL^0x9e3779b9517cc1b7UL;
 state.words32[0]=selected?other:before;state.words32[1]=selected?before:other;
 state.words64[0]=selected?other:before;state.words64[1]=selected?before:other;
 unsigned flags=request->function?update64(&state.words64[selected],seed):
     update32(&state.words32[selected],seed);
 unsigned char mask=seed&8?0x80:(unsigned char)(seed*11U^(seed>>3));
 unsigned char keep=seed&8?0x7f:(unsigned char)~(seed*7U);
 unsigned char flip=seed&8?0xff:(unsigned char)(seed*3U+1);
 unsigned shift=(seed&(request->function?7:3))*8,byte=(before>>shift)&255;
 unsigned expected_flags=((byte|mask)>>7)|((((byte|mask)&keep)==0)<<1)|
     (((((byte|mask)&keep)^flip)>>7)<<2);
 unsigned long expected=(before&~(255UL<<shift))|((unsigned long)(((byte|mask)&keep)^flip)<<shift);
 unsigned long first=request->function?state.words64[0]:state.words32[0];
 unsigned long second=request->function?state.words64[1]:state.words32[1];
 if(!request->function) {expected=(unsigned)expected;other=(unsigned)other;}
 closure_answer.result=flags;
 closure_answer.untouched=state.before!=0xa53c7812fedcba09UL || state.middle!=0x0123456789abcdefUL ||
     state.after!=0xdeadbeef01234567UL || (selected?second:first)!=expected || (selected?first:second)!=other ||
     flags!=expected_flags;
 closure_answer.values[0]=first;closure_answer.values[1]=second;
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
