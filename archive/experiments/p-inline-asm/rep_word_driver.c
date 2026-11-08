/* SPDX-License-Identifier: GPL-2.0-only */
/* One protected REP MOVSQ family; source count is in elements after SHR. */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
#ifdef REP_BYTE_DRIVER
#define REP_SETUP ""
#define REP_MOVE "rep movsb"
#else
#define REP_SETUP "shrq $3,%%rcx;"
#define REP_MOVE "rep movsq"
#endif
struct request { unsigned function,seed; };
struct answer { int result; unsigned untouched; unsigned long values[4]; };
struct answer closure_answer SEC(".bss.answer");
unsigned char bytes[64] SEC(".bss.bytes");
#define EX(type) ".pushsection __ex_table,\"a\"\n.balign 4\n.long 1b-.\n.long 2b-.\n.long " #type "\n.popsection\n"
#if defined(REP_WORD_MAYBE_NULL_SOURCE_DRIVER) || defined(REP_WORD_MAYBE_NULL_SOURCE_ZERO_DRIVER)
struct {
#ifdef REP_WORD_ARRAY_SOURCE_DRIVER
 int (*type)[2];
#else
 int (*type)[1];
#endif
 int (*max_entries)[1]; unsigned *key;
 unsigned char (*value)[16];
} source_map SEC(".maps");
static void *(*lookup_source)(void *, const void *) = (void *)1;
#endif
#if defined(REP_WORD_NULL_DRIVER) || defined(REP_WORD_BOUNDS_DRIVER) || defined(REP_WORD_SOURCE_BOUNDS_DRIVER) || defined(REP_WORD_NULL_SOURCE_DRIVER) || defined(REP_WORD_NULL_ZERO_DRIVER) || defined(REP_WORD_NULL_SOURCE_ZERO_DRIVER) || defined(REP_WORD_MAYBE_NULL_SOURCE_DRIVER) || defined(REP_WORD_MAYBE_NULL_SOURCE_ZERO_DRIVER)
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned long count=
#if defined(REP_WORD_NULL_ZERO_DRIVER) || defined(REP_WORD_NULL_SOURCE_ZERO_DRIVER) || defined(REP_WORD_MAYBE_NULL_SOURCE_ZERO_DRIVER)
 0;
#else
 8;
#endif
 void *dest=
#if defined(REP_WORD_NULL_DRIVER) || defined(REP_WORD_NULL_ZERO_DRIVER)
 (void *)0;
#elif defined(REP_WORD_BOUNDS_DRIVER)
 bytes+57;
#else
 bytes;
#endif
#if defined(REP_WORD_MAYBE_NULL_SOURCE_DRIVER) || defined(REP_WORD_MAYBE_NULL_SOURCE_ZERO_DRIVER)
 unsigned key=0;
 const void *src=lookup_source(&source_map,&key);
#else
 const void *src=
#if defined(REP_WORD_NULL_SOURCE_DRIVER) || defined(REP_WORD_NULL_SOURCE_ZERO_DRIVER)
 (const void *)0;
#elif defined(REP_WORD_SOURCE_BOUNDS_DRIVER)
 bytes+57;
#else
 bytes;
#endif
#endif
 asm volatile(REP_SETUP "1:" REP_MOVE ";2:\n" EX(3)
              : "+c"(count),"+D"(dest),"+S"(src) : : "memory","cc");
 return 0;
}
#else
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511, n=
#ifdef REP_BYTE_DRIVER
 seed&31;
#else
 (seed&3)*8;
#endif
 unsigned long count=n, a=seed==0?0:seed==1?~0UL:(seed*0x9e3779b97f4a7c15UL),
               b=seed&1?a:a^0x8000000000000000UL;
 unsigned char carry,zero,sign,overflow,parity;
 void *dest=bytes+8+((seed>>3)&7);const void *src=bytes+4+((seed>>5)&7);
 void *initial_dest=dest;const void *initial_src=src;
 _Pragma("unroll")
 for(unsigned i=0;i<64;i++) bytes[i]=(i*29+seed*17)^0xa5;
#define COPY(type) asm volatile(REP_SETUP "cmpq %[b],%[a];stc;1:" REP_MOVE ";2:\n" EX(type) \
 : "+c"(count),"+D"(dest),"+S"(src),"=@ccc"(carry),"=@ccz"(zero), \
   "=@ccs"(sign),"=@cco"(overflow),"=@ccp"(parity) : [a] "r"(a),[b] "r"(b) : "memory")
 if(request->function) {COPY(14);} else {COPY(3);}
#undef COPY
 closure_answer.result=carry|(zero<<1)|(sign<<2)|(overflow<<3)|(parity<<4);
 closure_answer.untouched=count!=0 || dest!=(unsigned char *)initial_dest+n || src!=(const unsigned char *)initial_src+n;
 unsigned long hash=0,low=0,high=0;
 _Pragma("unroll")
 for(unsigned i=0;i<64;i++) hash=hash*131+bytes[i];
 _Pragma("unroll")
 for(unsigned i=0;i<8;i++){low|=(unsigned long)bytes[i]<<(i*8);high|=(unsigned long)bytes[56+i]<<(i*8);}
 closure_answer.values[0]=hash;closure_answer.values[1]=low;closure_answer.values[2]=high;
 closure_answer.values[3]=n;
 return 0;
}
#endif
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
int rep_word_encoding_check(void);
int main(void) {
#ifndef REP_BYTE_DRIVER
 if (rep_word_encoding_check()) return 1;
#endif
 for(unsigned function=0;function<2;function++)for(unsigned seed=0;seed<512;seed++) {
  struct request request={function,seed};write_closure_driver(&request);
  printf("CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,closure_answer.result,
         closure_answer.untouched,closure_answer.values[0],closure_answer.values[1],
         closure_answer.values[2],closure_answer.values[3]);
 }
 return 0;
}
#endif
