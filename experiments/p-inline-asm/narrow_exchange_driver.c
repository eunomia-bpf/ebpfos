/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request { unsigned function, seed; };
struct answer { int result; unsigned untouched; unsigned long values[4]; };
struct answer closure_answer SEC(".bss.answer");
#ifdef NARROW_XCHG_UNMARKED_RAW
#define ENTRY_SECTION "raw_tracepoint/test"
#else
#define ENTRY_SECTION "syscall"
#endif
/* The halfwords are deliberately at odd addresses. Widening the exchange
 * would alter another word or a guard, even on a successful call. */
struct __attribute__((packed,aligned(8))) bytes {
 unsigned char before, words[4], after[7];
};
struct __attribute__((packed,aligned(8))) halfwords {
 unsigned char before; unsigned short words[4]; unsigned char after[7];
};
struct bytes bytes SEC(".bss.bytes");
struct halfwords halfwords SEC(".bss.halfwords");
#define DEFINE(name,type,suffix,record,width) \
static __attribute__((noinline)) type name##_exchange(type *ptr,type value) { \
 asm volatile("xchg" suffix " %0,%1" : "+r"(value),"+m"(*ptr) : : "memory"); \
 return value; \
} \
static __attribute__((noinline)) type name##_locked_exchange(type *ptr,type value) { \
 asm volatile("lock; xchg" suffix " %0,%1" : "+r"(value),"+m"(*ptr) : : "memory"); \
 return value; \
} \
static __attribute__((noinline)) void name(unsigned seed) { \
 type initial=(type)(seed*0x9e3779b97f4a7c15UL); \
 if(seed==0)initial=0;else if(seed==1)initial=~(type)0; \
 else if(seed==2)initial=((type)1<<(width-1))-1;else if(seed==3)initial=(type)1<<(width-1); \
 unsigned selected=(seed&1)+1; \
 record.before=0xc7;record.words[0]=(type)0xa57; \
 record.words[1]=initial;record.words[2]=initial;record.words[3]=(type)0xb9; \
 for(unsigned i=0;i<7;++i)record.after[i]=(unsigned char)(0xd3+i); \
 type wanted=(type)(seed*0x71a5b309837feeadUL+1); \
 type first=name##_exchange(&record.words[selected],wanted); \
 type intermediate=record.words[selected]; \
 type second=name##_locked_exchange(&record.words[selected],(type)~initial); \
 closure_answer.result=0; \
 closure_answer.untouched=first!=initial || second!=wanted || \
  intermediate!=wanted || record.words[selected]!=(type)~initial || \
  record.words[selected^3]!=initial || record.words[0]!=(type)0xa57 || \
  record.words[3]!=(type)0xb9 || record.before!=0xc7; \
 for(unsigned i=0;i<7;++i)closure_answer.untouched|=record.after[i]!=(unsigned char)(0xd3+i); \
 closure_answer.values[0]=first;closure_answer.values[1]=second; \
 closure_answer.values[2]=record.words[selected];closure_answer.values[3]=intermediate; \
}
DEFINE(update8,unsigned char,"b",bytes,8)
DEFINE(update16,unsigned short,"w",halfwords,16)
#ifdef NARROW_XCHG_SHORT_SPAN
unsigned char short_span[1] SEC(".bss.short_span");
SEC(ENTRY_SECTION) int write_closure_driver(const struct request *request) {
 unsigned short value=(unsigned short)request->seed;
 asm volatile("xchgw %0,%1" : "+r"(value),"+m"(*(unsigned short *)short_span) : : "memory");
 closure_answer.values[0]=value;return 0;
}
#else
SEC(ENTRY_SECTION) int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511;
 if(request->function)update16(seed);else update8(seed);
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
