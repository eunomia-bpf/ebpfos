/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");
struct counters32 {unsigned words[4];};
struct counters64 {unsigned long words[4];};
struct counters32 counter32 SEC(".bss.counter32");
struct counters64 counter64 SEC(".bss.counter64");
#ifdef EXCHANGE_DESCRIPTOR_DRIVER
/* Alignment belongs to the actual caller object, not an invented fact in
 * these helpers. Observe the memory in the caller after each exchange. */
#define DEFINE_HELPERS(name,type,suffix) \
static __attribute__((noinline)) type name##_exchange(type *address,type value) { \
 asm volatile("xchg" suffix " %0,%1" : "+r"(value),"+m"(*address) : : "memory"); \
 return value; \
} \
static __attribute__((noinline)) type name##_locked_exchange(type *address,type value) { \
 asm volatile("lock; xchg" suffix " %0,%1" : "+r"(value),"+m"(*address)); \
 return value; \
}
#define EXCHANGE(name,suffix,address,value) value=name##_exchange(address,value)
#define LOCKED_EXCHANGE(name,suffix,address,value) value=name##_locked_exchange(address,value)
#elif defined(FOLLOWING_ALIGNMENT_DRIVER)
/* The pointer remains an argument. Only the volatile access after XCHG
 * proves its alignment in the source body; no caller annotation is added. */
#define DEFINE_HELPERS(name,type,suffix) \
static __attribute__((noinline)) type name##_exchange(volatile type *address,type value) { \
 asm volatile("xchg" suffix " %0,%1" : "+r"(value),"+m"(*address) : : "memory"); \
 closure_answer.values[3]=*address;return value; \
} \
static __attribute__((noinline)) type name##_locked_exchange(volatile type *address,type value) { \
 asm volatile("lock; xchg" suffix " %0,%1" : "+r"(value),"+m"(*address) : : "memory"); \
 closure_answer.values[3]=*address;return value; \
}
#define EXCHANGE(name,suffix,address,value) value=name##_exchange(address,value)
#define LOCKED_EXCHANGE(name,suffix,address,value) value=name##_locked_exchange(address,value)
#else
#define DEFINE_HELPERS(name,type,suffix)
#define EXCHANGE(name,suffix,address,value) \
 asm volatile("xchg" suffix " %0,%1" : "+r"(value),"+m"(*address) : : "memory")
#define LOCKED_EXCHANGE(name,suffix,address,value) \
 asm volatile("lock; xchg" suffix " %0,%1" : "+r"(value),"+m"(*address) : : "memory")
#endif
#define DEFINE(name,type,suffix,scale,record,width) \
DEFINE_HELPERS(name,type,suffix) \
static __attribute__((noinline)) void name(unsigned seed) { \
 type initial=(type)(seed*0x9e3779b97f4a7c15UL); \
 if(seed==0)initial=0;else if(seed==1)initial=~(type)0; \
 else if(seed==2)initial=((type)1<<(width-1))-1;else if(seed==3)initial=(type)1<<(width-1); \
 unsigned selected=(seed&1)+1; \
 record.words[0]=(type)0xa57;record.words[1]=initial; \
 record.words[2]=initial;record.words[3]=(type)0xb9; \
 type *address;unsigned long index=seed&1; \
 asm("leaq (%1,%2," scale "),%0" : "=r"(address) : "r"(&record.words[1]),"r"(index)); \
 type first=(type)(seed*0x71a5b309837feeadUL+1),wanted=first; \
 type second=~initial; \
 EXCHANGE(name,suffix,address,first); \
 type intermediate=record.words[selected]; \
 LOCKED_EXCHANGE(name,suffix,address,second); \
 closure_answer.result=0;closure_answer.untouched=first!=initial || second!=wanted || \
  intermediate!=wanted || record.words[selected]!=(type)~initial || \
  record.words[selected^3]!=initial || record.words[0]!=(type)0xa57 || record.words[3]!=(type)0xb9; \
 closure_answer.values[0]=first;closure_answer.values[1]=second; \
 closure_answer.values[2]=record.words[selected];closure_answer.values[3]=intermediate; \
}
DEFINE(update32,unsigned,"l","4",counter32,32)
DEFINE(update64,unsigned long,"q","8",counter64,64)
#ifdef XCHG_MISALIGNED_DRIVER
#if XCHG_MISALIGNED_BITS == 32
#define WORD unsigned
#define INSTRUCTION "xchgl %k0,%1"
#else
#define WORD unsigned long
#define INSTRUCTION "xchgq %q0,%1"
#endif
struct __attribute__((packed,aligned(8))) unaligned_record {
 unsigned char before;WORD value;unsigned char after[7];
};
struct unaligned_record misaligned SEC(".bss.misaligned");
SEC("syscall") int write_closure_driver(const struct request *request) {
 WORD old=request->seed;
 asm volatile(INSTRUCTION : "+r"(old),"+m"(misaligned.value) : : "memory");
 closure_answer.values[0]=old;return 0;
}
#else
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511;
 if(request->function)update64(seed);else update32(seed);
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
   closure_answer.untouched,closure_answer.values[0],closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
 }
 return 0;
}
#endif
