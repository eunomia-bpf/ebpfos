/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
/* Linux's own four-byte SMP lock-site annotation, not executable bytes. */
#define LOCK_SITE ".pushsection .smp_locks,\"a\"\n.balign 4\n.long 671f-.\n.popsection\n671:\n\tlock; "
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");
#if !defined(LOCAL_ARITHMETIC_DRIVER) && !defined(LOCAL_EXCHANGE_DRIVER)
struct atomic_record {unsigned long values[8];};
struct atomic_record atomic_cells[2] SEC(".bss.atomic_cells");
struct atomic_record atomic_snapshot SEC(".bss.atomic_snapshot");
/* The selected pointer remains an argument; its earlier source atomic proves
 * alignment locally. No caller alignment annotation is added by the lifter. */
static __attribute__((noinline)) unsigned long atomic_at_pointer(
    struct atomic_record *record,unsigned long expected,unsigned long value,
    unsigned mode) {
  atomic_snapshot=*record;
  volatile unsigned long *memory=&record->values[0];
  unsigned long before=__atomic_fetch_add(memory,0,__ATOMIC_SEQ_CST);
  if (!mode) {
    unsigned char success;
    asm volatile(LOCK_SITE "cmpxchgq %3,%1"
        : "=@cce"(success), "+m"(*memory), "+a"(expected)
        : "r"(value) : "memory");
    closure_answer.result=success;
    return before^expected;
  }
  asm volatile(LOCK_SITE "xaddq %0,%1"
      : "+r"(value), "+m"(*memory) : : "memory");
  closure_answer.result=0;
  return before^value;
}
#endif
#if defined(LOCAL_ARITHMETIC_DRIVER) || defined(LOCAL_EXCHANGE_DRIVER)
struct __attribute__((packed,aligned(8))) local_counter32 {unsigned before;unsigned char pad;unsigned counter;unsigned char after;};
struct __attribute__((packed,aligned(8))) local_counter64 {unsigned long before;unsigned char pad;unsigned long counter;unsigned char after;};
struct local_counter32 local32 SEC(".bss.local32");
struct local_counter64 local64 SEC(".bss.local64");
#endif
#ifdef LOCAL_ARITHMETIC_DRIVER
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
#ifdef LOCAL_EXCHANGE_DRIVER
#define LOCAL_EXCHANGES(type,suffix,local) do { \
 local.before=0xa57;local.pad=0x7a;local.counter=(type)initial;local.after=0xb9; \
 type delta=(type)value;unsigned char success; \
 asm volatile("xadd" suffix " %0,%1" : "+r"(delta),"+m"(local.counter) : : "memory","cc"); \
 unsigned long trace=(unsigned long)delta;type expected=(type)(initial+value); \
 type desired=(type)(value^0xa47de725689bc301UL); \
 if(seed&1) expected^=1; \
 asm volatile("cmpxchg" suffix " %3,%1" : "+a"(expected),"+m"(local.counter),"=@ccz"(success) : "r"(desired) : "memory"); \
 trace^=(unsigned long)expected*0x9e3779b97f4a7c15UL; \
 unsigned flags=success;expected=local.counter;desired=~desired; \
 asm volatile("cmpxchg" suffix " %3,%1" : "+a"(expected),"+m"(local.counter),"=@ccz"(success) : "r"(desired) : "memory"); \
 flags|=(unsigned)success<<1;trace^=(unsigned long)expected; \
 closure_answer.result=flags;closure_answer.values[2]=(unsigned long)local.counter; \
 closure_answer.values[3]=trace;closure_answer.untouched=(local.before!=0xa57)||(local.pad!=0x7a)||(local.after!=0xb9); \
} while(0)
#endif
SEC("syscall") int write_closure_driver(const struct request *request) {
  unsigned seed=request->seed&511;
  unsigned long initial=seed<64?1UL<<seed:seed<128?~(1UL<<(seed-64)):
      (seed*0x9e3779b97f4a7c15UL)^0xdeadbeef071a3579UL;
#if defined(LOCAL_ARITHMETIC_DRIVER) || defined(LOCAL_EXCHANGE_DRIVER)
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
#elif defined(LOCAL_EXCHANGE_DRIVER)
  if(request->function) {LOCAL_EXCHANGES(unsigned long,"q",local64);}
  else {LOCAL_EXCHANGES(unsigned,"l",local32);}
#else
  for(unsigned cell=0;cell<2;++cell)for(unsigned word=0;word<8;++word)
    atomic_cells[cell].values[word]=word?initial^(word*0x9e3779b97f4a7c15UL):initial;
  unsigned selected=seed&1;
  closure_answer.values[3]=atomic_at_pointer(&atomic_cells[selected],
      selected?initial:~initial,value,request->function);
  closure_answer.values[2]=atomic_cells[selected].values[0];
  closure_answer.values[3]^=atomic_snapshot.values[seed&7];
  closure_answer.untouched=atomic_cells[selected^1].values[0]!=initial;
  for(unsigned word=0;word<8;++word) {
    unsigned long expected=word?initial^(word*0x9e3779b97f4a7c15UL):initial;
    closure_answer.untouched|=atomic_snapshot.values[word]!=expected ||
      (word && atomic_cells[selected].values[word]!=expected) || atomic_cells[selected^1].values[word]!=expected;
  }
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
