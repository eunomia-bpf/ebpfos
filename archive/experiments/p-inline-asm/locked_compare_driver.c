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

/* No source access supplies alignment inside either argument-taking helper.
 * Exercise success and failure, both result orders, and an accumulator-only
 * exchange, with and without a compiler memory clobber. */
#define COMPARES(type,suffix,modifier) \
static __attribute__((noinline)) void compare##suffix(type *memory,type expected,type desired) { \
 unsigned char first,second;type old=expected; \
 asm volatile("lock; cmpxchg" #suffix " %" #modifier "3,%1" \
     : "=@ccz"(first),"+m"(*memory),"+a"(old) : "r"(desired) : "memory"); \
 closure_answer.values[0]=old; \
 old=expected;type next=~desired; \
 asm volatile("lock; cmpxchg" #suffix " %" #modifier "2,%1" \
     : "+a"(old),"+m"(*memory) : "r"(next)); \
 closure_answer.values[1]=old; \
 old=desired; \
 asm volatile("lock; cmpxchg" #suffix " %" #modifier "3,%1" \
     : "+a"(old),"+m"(*memory),"=@ccz"(second) : "r"(expected)); \
 closure_answer.values[2]=old;closure_answer.result=first|(second<<1); \
}
COMPARES(unsigned,l,k)
COMPARES(unsigned long,q,q)

#ifdef CMP_MISALIGNED_DRIVER
#if CMP_MISALIGNED_BITS == 32
#define WORD unsigned
#define INSTRUCTION "lock; cmpxchgl %k3,%1"
#else
#define WORD unsigned long
#define INSTRUCTION "lock; cmpxchgq %q3,%1"
#endif
struct __attribute__((packed,aligned(8))) unaligned_record {
 unsigned char before;WORD value;unsigned char after[7];
};
struct unaligned_record misaligned SEC(".bss.misaligned");
SEC("syscall") int write_closure_driver(const struct request *request) {
 WORD old=request->seed;unsigned char success;
 asm volatile(INSTRUCTION : "=@ccz"(success),"+m"(misaligned.value),"+a"(old)
     : "r"((WORD)request->function) : "memory");
 closure_answer.values[0]=old;closure_answer.result=success;return 0;
}
#else
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511,selected=seed&1;
 unsigned long initial=seed<64?1UL<<seed:seed<128?~(1UL<<(seed-64)):
     (seed*0x9e3779b97f4a7c15UL)^0xdeadbeef071a3579UL;
 unsigned long desired=seed%4==0?initial:seed%4==1?~initial:
     seed%4==2?1UL:(1UL<<63);
 unsigned long expected=seed&2?initial^1:initial;
 for(unsigned i=0;i<2;++i) {
  words32[i]=(struct record32){0xa57,(unsigned)initial,0xb9};
  words64[i]=(struct record64){0xa57,initial,0xb9};
 }
 if(request->function) {
  compareq(&words64[selected].value,expected,desired);
  closure_answer.values[3]=words64[selected].value;
  closure_answer.untouched=words64[selected^1].value!=initial;
 } else {
  comparel(&words32[selected].value,(unsigned)expected,(unsigned)desired);
  closure_answer.values[3]=words32[selected].value;
  closure_answer.untouched=words32[selected^1].value!=(unsigned)initial;
 }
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
