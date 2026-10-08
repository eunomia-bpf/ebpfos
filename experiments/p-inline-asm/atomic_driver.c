/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
/* Linux's own four-byte SMP lock-site annotation, not executable bytes. */
#define LOCK_SITE ".pushsection .smp_locks,\"a\"\n.balign 4\n.long 671f-.\n.popsection\n671:\n\tlock "
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");
#ifdef LOCAL_ARITHMETIC_DRIVER
struct __attribute__((packed,aligned(8))) local_counter32 {unsigned before;unsigned char pad;unsigned counter;unsigned char after;};
struct __attribute__((packed,aligned(8))) local_counter64 {unsigned long before;unsigned char pad;unsigned long counter;unsigned char after;};
struct local_counter32 local32 SEC(".bss.local32");
struct local_counter64 local64 SEC(".bss.local64");
#define LOCAL_UPDATES(type,suffix,local) do { \
 local.before=0xa57;local.pad=0x7a;local.counter=(type)initial;local.after=0xb9; \
 type delta=(type)value;unsigned char flag; \
 asm volatile("inc" suffix " %0" : "+m"(local.counter),"=@ccs"(flag) : : "memory"); \
 unsigned flags=flag;unsigned long trace=(unsigned long)local.counter; \
 asm volatile("dec" suffix " %0" : "+m"(local.counter),"=@ccz"(flag) : : "memory"); \
 flags|=(unsigned)flag<<1;trace^=(unsigned long)local.counter*0x9e3779b97f4a7c15UL; \
 asm volatile("add" suffix " %2,%0" : "+m"(local.counter),"=@ccs"(flag) : "r"(delta) : "memory"); \
 flags|=(unsigned)flag<<2;trace^=(unsigned long)local.counter*0xa47de725689bc301UL; \
 asm volatile("sub" suffix " %2,%0" : "+m"(local.counter),"=@ccz"(flag) : "r"(delta) : "memory"); \
 flags|=(unsigned)flag<<3;trace^=(unsigned long)local.counter*0xed751b23UL; \
 asm volatile("add" suffix " $3,%0" : "+m"(local.counter),"=@ccs"(flag) : : "memory"); \
 flags|=(unsigned)flag<<4;trace^=(unsigned long)local.counter; \
 asm volatile("sub" suffix " $3,%0" : "+m"(local.counter),"=@ccz"(flag) : : "memory"); \
 flags|=(unsigned)flag<<5; \
 closure_answer.result=flags;closure_answer.values[2]=(unsigned long)local.counter; \
 closure_answer.values[3]=trace;closure_answer.untouched=(local.before!=0xa57)||(local.pad!=0x7a)||(local.after!=0xb9); \
} while(0)
#endif
SEC("syscall") int write_closure_driver(const struct request *request) {
  unsigned seed=request->seed&511;
  unsigned long initial=seed<64?1UL<<seed:seed<128?~(1UL<<(seed-64)):
      (seed*0x9e3779b97f4a7c15UL)^0xdeadbeef071a3579UL;
#ifdef LOCAL_ARITHMETIC_DRIVER
  if(seed==0) initial=0;
  else if(seed==1) initial=~0UL;
  else if(seed==2) initial=request->function?0x7fffffffffffffffUL:0x7fffffffUL;
  else if(seed==3) initial=request->function?0x8000000000000000UL:0x80000000UL;
#endif
  unsigned long value=seed%4==0?initial:seed%4==1?~initial:seed%4==2?1UL:(1UL<<63);
  closure_answer.values[0]=initial;closure_answer.values[1]=value;
  closure_answer.values[2]=initial;
#ifdef LOCAL_ARITHMETIC_DRIVER
  if(request->function) {LOCAL_UPDATES(unsigned long,"q",local64);}
  else {LOCAL_UPDATES(unsigned,"l",local32);}
#else
  if (!request->function) {
    unsigned char success;
    unsigned long expected=seed&1?initial:~initial;
    asm volatile(LOCK_SITE "cmpxchgq %3,%1"
        : "=@cce"(success), "+m"(closure_answer.values[2]), "+a"(expected)
        : "r"(value) : "memory");
    closure_answer.result=success;closure_answer.values[3]=expected;
  } else {
    asm volatile(LOCK_SITE "xaddq %0,%1"
        : "+r"(value), "+m"(closure_answer.values[2]) : : "memory");
    closure_answer.result=0;closure_answer.values[3]=value;
  }
#endif
#ifndef LOCAL_ARITHMETIC_DRIVER
  closure_answer.untouched=0;
#endif
  return 0;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
int main(void) {
  for (unsigned function=0;function<2;++function) for (unsigned seed=0;seed<512;++seed) {
    struct request request={function,seed};write_closure_driver(&request);
    printf("CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,
        closure_answer.result,closure_answer.untouched,closure_answer.values[0],
        closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
  }
  return 0;
}
#endif
