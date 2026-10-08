/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");
static struct {unsigned before,words[2],after;} state SEC(".data.words")={0xa53c7812,{0,0},0xdeadbeef};
#define CHANGE(word,offset,constraint) do { \
 unsigned char *byte=(unsigned char *)&state.words[word]+offset; \
 asm volatile("lock orb %b1,%0" : "+m"(*byte) : constraint((unsigned long)mask) : "memory"); \
 asm volatile("lock andb %b1,%0" : "+m"(*byte) : constraint((unsigned long)keep) : "memory"); \
 asm volatile("lock; xorb %b1,%0" : "+m"(*byte) : constraint((unsigned long)flip) : "memory"); \
} while(0)
#define AT_BYTE(word,constraint) do { \
 switch(seed&3) {case 0:CHANGE(word,0,constraint);break;case 1:CHANGE(word,1,constraint);break; \
 case 2:CHANGE(word,2,constraint);break;default:CHANGE(word,3,constraint);break;} \
} while(0)
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511,selected=(seed>>2)&1;
 unsigned before=seed*0x9e3779b9U^0x517cc1b7U,other=seed*0x71a5b309U^0x837feeadU;
 state.words[0]=selected?other:before;state.words[1]=selected?before:other;
 unsigned char mask=request->function?0x80:(unsigned char)(seed*11U^(seed>>3));
 unsigned char keep=request->function?0x7f:(unsigned char)~(seed*7U);
 unsigned char flip=request->function?0xff:(unsigned char)(seed*3U+1);
 if(request->function) {
  // Separate sites retain immediate constraints in native Clang and LLVM MC.
  mask=0x80;keep=0x7f;flip=0xff;
  if(selected) {AT_BYTE(1,"iq");} else {AT_BYTE(0,"iq");}
 } else {
  if(selected) {AT_BYTE(1,"q");} else {AT_BYTE(0,"q");}
 }
 unsigned shift=(seed&3)*8,byte=(before>>shift)&255;
 unsigned expected=(before&~(255U<<shift))|((((byte|mask)&keep)^flip)<<shift);
 closure_answer.result=0;
 closure_answer.untouched=state.before!=0xa53c7812 || state.after!=0xdeadbeef ||
     state.words[selected]!=expected || state.words[selected^1]!=other;
 closure_answer.values[0]=state.words[0];closure_answer.values[1]=state.words[1];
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
