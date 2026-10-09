/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");
struct record32 {unsigned before,value,after;};
struct record64 {unsigned long before,value,after;};
struct record32 words32[2] SEC(".bss.words32");
struct record64 words64[2] SEC(".bss.words64");

/* No source access supplies the helpers' memory alignment. Each pair restores
 * the word; flags observe both intermediate results and restored boundaries. */
#define UPDATES(type,suffix) \
static __attribute__((noinline)) void update##suffix(type *memory,type delta) { \
 unsigned char flag;unsigned flags; \
 asm volatile("lock; add" #suffix " %2,%0" : "+m"(*memory),"=@ccs"(flag) : "r"(delta) : "memory"); \
 flags=flag; \
 asm volatile("lock; sub" #suffix " %2,%0" : "+m"(*memory),"=@ccz"(flag) : "r"(delta)); \
 flags|=(unsigned)flag<<1; \
 asm volatile("lock; sub" #suffix " %2,%0" : "+m"(*memory),"=@ccs"(flag) : "r"(delta)); \
 flags|=(unsigned)flag<<2; \
 asm volatile("lock; add" #suffix " %2,%0" : "+m"(*memory),"=@ccz"(flag) : "r"(delta) : "memory"); \
 flags|=(unsigned)flag<<3; \
 asm volatile("lock; add" #suffix " $-128,%0" : "+m"(*memory),"=@ccs"(flag)); \
 flags|=(unsigned)flag<<4; \
 asm volatile("lock; sub" #suffix " $-128,%0" : "+m"(*memory),"=@ccz"(flag) : : "memory"); \
 flags|=(unsigned)flag<<5; \
 asm volatile("lock; sub" #suffix " $-2147483648,%0" : "+m"(*memory),"=@ccs"(flag) : : "memory"); \
 flags|=(unsigned)flag<<6; \
 asm volatile("lock; add" #suffix " $-2147483648,%0" : "+m"(*memory),"=@ccz"(flag)); \
 flags|=(unsigned)flag<<7; \
 asm volatile("lock; add" #suffix " %1,%0" : "+m"(*memory) : "r"(delta)); \
 asm volatile("lock; sub" #suffix " %1,%0" : "+m"(*memory) : "r"(delta) : "memory"); \
 closure_answer.result=flags; \
}
UPDATES(unsigned,l)
UPDATES(unsigned long,q)

#ifdef ADDSUB_MISALIGNED_DRIVER
#if ADDSUB_MISALIGNED_BITS == 32
#define WORD unsigned
#define INSTRUCTION "lock; addl $3,%0"
#else
#define WORD unsigned long
#define INSTRUCTION "lock; subq $-128,%0"
#endif
struct __attribute__((packed,aligned(8))) unaligned_record {
 unsigned char before;WORD value;unsigned char after[7];
};
struct unaligned_record misaligned SEC(".bss.misaligned");
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned char flag;
 asm volatile(INSTRUCTION : "+m"(misaligned.value),"=@ccz"(flag) : : "memory");
 closure_answer.result=flag;return 0;
}
#else
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511,selected=seed&1;
 unsigned long initial=seed*0x9e3779b97f4a7c15UL^0xdeadbeef071a3579UL;
 unsigned long delta=seed*0xd1b54a32d192ed03UL^0x3579021UL;
 if(seed==0)initial=0;else if(seed==1)initial=~0UL;
 else if(seed==2)initial=request->function?0x7fffffffffffffffUL:0x7fffffffUL;
 else if(seed==3)initial=request->function?0x8000000000000000UL:0x80000000UL;
 switch(seed&7) {
 case 0:delta=0;break;case 1:delta=1;break;case 2:delta=~0UL;break;
 case 3:delta=request->function?0x8000000000000000UL:0x80000000UL;break;
 case 4:delta=-128UL;break;case 5:delta=-2147483648UL;break;
 }
 for(unsigned i=0;i<2;++i) {
  words32[i]=(struct record32){0xa57,(unsigned)initial,0xb9};
  words64[i]=(struct record64){0xa57,initial,0xb9};
 }
 if(request->function)updateq(&words64[selected].value,delta);
 else updatel(&words32[selected].value,(unsigned)delta);
 closure_answer.values[0]=request->function?initial:(unsigned)initial;
 closure_answer.values[1]=request->function?words64[selected].value:words32[selected].value;
 closure_answer.values[2]=request->function?words64[selected^1].value:words32[selected^1].value;
 closure_answer.values[3]=request->function?delta:(unsigned)delta;
 closure_answer.untouched=closure_answer.values[0]!=closure_answer.values[1] ||
     closure_answer.values[0]!=closure_answer.values[2];
 for(unsigned i=0;i<2;++i)
  closure_answer.untouched|=words32[i].before!=0xa57 || words32[i].after!=0xb9 ||
      words64[i].before!=0xa57 || words64[i].after!=0xb9;
 return 0;
}
#endif
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
int main(void) {
 for(unsigned function=0;function<2;++function)for(unsigned seed=0;seed<512;++seed) {
  struct request request={function,seed};write_closure_driver(&request);
  printf("CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,
      closure_answer.result,closure_answer.untouched,closure_answer.values[0],
      closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
 }
 return 0;
}
#endif
