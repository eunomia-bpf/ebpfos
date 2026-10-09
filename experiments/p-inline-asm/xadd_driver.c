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

/* The scalar read supplies alignment for ordinary BPF atomics. The
 * descriptor variant omits all such accesses in both word helpers. */
#ifdef XADD_DESCRIPTOR_DRIVER
#define QWORD_ALIGNMENT(memory) ((void)0)
#define DWORD_ALIGNMENT(memory) ((void)0)
#else
#define QWORD_ALIGNMENT(memory) ((void)*(volatile unsigned long *)(memory))
#define DWORD_ALIGNMENT(memory) ((void)*(volatile unsigned *)(memory))
#endif
#define EXCHANGES(type,suffix,alignment,modifier) \
static __attribute__((noinline)) void exchange##suffix(type *memory,type delta,type next) { \
 alignment; \
 asm volatile("lock; xadd" #suffix " %" #modifier "0,%1" : "+r"(delta),"+m"(*memory) : : "memory"); \
 asm volatile("lock xadd" #suffix " %" #modifier "0,%1" : "+r"(next),"+m"(*memory)); \
 closure_answer.values[0]=delta;closure_answer.values[1]=next; \
}
EXCHANGES(unsigned,l,DWORD_ALIGNMENT(memory),k)
EXCHANGES(unsigned long,q,QWORD_ALIGNMENT(memory),q)

#ifdef XADD_MISALIGNED_DRIVER
#ifndef XADD_MISALIGNED_BITS
#define XADD_MISALIGNED_BITS 64
#endif
#if XADD_MISALIGNED_BITS == 32
#define MISALIGNED_WORD unsigned
#define MISALIGNED_XADD "lock; xaddl %k0,%1"
#else
#define MISALIGNED_WORD unsigned long
#define MISALIGNED_XADD "lock; xaddq %q0,%1"
#endif
struct __attribute__((packed,aligned(8))) unaligned_record {
 unsigned char before;MISALIGNED_WORD value;unsigned char after[7];
};
struct unaligned_record misaligned SEC(".bss.misaligned");
SEC("syscall") int write_closure_driver(const struct request *request) {
 MISALIGNED_WORD value=request->seed;
 asm volatile(MISALIGNED_XADD : "+r"(value),"+m"(misaligned.value) : : "memory");
 closure_answer.values[0]=value;
 return 0;
}
#else
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511,selected=seed&1;
 unsigned long initial=seed<64?1UL<<seed:seed<128?~(1UL<<(seed-64)):
     seed*0x9e3779b97f4a7c15UL^0xdeadbeef071a3579UL;
 if(seed==0) initial=0;
 else if(seed==1) initial=~0UL;
 unsigned long delta=seed%4==0?initial:seed%4==1?~initial:seed%4==2?1UL:1UL<<63;
 unsigned long next=seed*0x517cc1b7837feeadUL^0x9e3779b97f4a7c15UL;
 unsigned long other=~initial,before=0xa53c7812fedcba09UL,after=0xdeadbeef01234567UL;
 if(!request->function) {
  initial=(unsigned)initial;delta=(unsigned)delta;next=(unsigned)next;
  other=(unsigned)other;before=(unsigned)before;after=(unsigned)after;
 }
 for(unsigned i=0;i<2;++i) {
  words32[i].before=before;words32[i].value=i==selected?initial:other;words32[i].after=after;
  words64[i].before=before;words64[i].value=i==selected?initial:other;words64[i].after=after;
 }
 if(request->function) exchangeq(&words64[selected].value,delta,next);
 else exchangel(&words32[selected].value,delta,next);
 closure_answer.values[2]=request->function?words64[selected].value:words32[selected].value;
 unsigned long second=initial+delta,final=second+next;
 if(!request->function) {second=(unsigned)second;final=(unsigned)final;}
 closure_answer.result=0;
 closure_answer.untouched=closure_answer.values[0]!=initial ||
     closure_answer.values[1]!=second || closure_answer.values[2]!=final;
 for(unsigned i=0;i<2;++i) {
  if(request->function) closure_answer.untouched|=words64[i].before!=before ||
      words64[i].after!=after || words64[i].value!=(i==selected?final:other);
  else closure_answer.untouched|=words32[i].before!=before ||
      words32[i].after!=after || words32[i].value!=(i==selected?final:other);
 }
 closure_answer.values[3]=request->function?words64[selected^1].value:words32[selected^1].value;
 return 0;
}
#endif
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
int main(void) {
 for(unsigned function=0;function<2;++function)for(unsigned seed=0;seed<512;++seed) {
  struct request request={function,seed};write_closure_driver(&request);
  printf("CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,closure_answer.result,
      closure_answer.untouched,closure_answer.values[0],closure_answer.values[1],
      closure_answer.values[2],closure_answer.values[3]);
 }
 return 0;
}
#endif
