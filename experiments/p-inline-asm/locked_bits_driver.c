/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");
#ifdef LOCKED_BITS_DESCRIPTOR_DRIVER
#define THIRD_OPERATION "bts"
#define SOURCE_ALIGNMENT(memory)
#define IMMEDIATE_CLOBBER
#define VOID_UPDATES(suffix,word,index) do { \
 asm volatile("lock; bts" suffix " %1,%0" : "+m"(word) : "r"(index) : "memory"); \
 asm volatile("lock; btr" suffix " %1,%0" : "+m"(word) : "r"(index) : "memory"); \
 asm volatile("lock; bts" suffix " $255,%0" : "+m"(word)); \
 asm volatile("lock; btr" suffix " $255,%0" : "+m"(word)); \
} while(0)
#else
#define THIRD_OPERATION "btc"
#define SOURCE_ALIGNMENT(memory) (void)*memory
#define IMMEDIATE_CLOBBER : "memory"
#define VOID_UPDATES(suffix,word,index)
#endif
#define BIT_OPERATIONS(suffix,word,index) do { \
 asm volatile("lock; bts" suffix " %3,%0" : "+m"(word),"=@ccc"(carry),"=@ccnc"(inverse) : "r"(index) : "memory"); \
 flags=carry|(inverse<<1); \
 asm volatile("lock; btr" suffix " %2,%0" : "+m"(word),"=@ccc"(carry) : "r"(index) : "memory"); \
 flags|=carry<<2; \
 asm volatile("lock; " THIRD_OPERATION suffix " %2,%0" : "+m"(word),"=@ccnc"(inverse) : "r"(index) : "memory"); \
 flags|=inverse<<3; \
} while(0)
#define DEFINE_UPDATE(name,type,suffix) \
static __attribute__((noinline)) unsigned name(volatile type *memory,type index) { \
 /* Descriptor mode supplies no source alignment access. */ \
 SOURCE_ALIGNMENT(memory); \
 unsigned flags;unsigned char carry,inverse; \
 BIT_OPERATIONS(suffix,*memory,index); \
 asm volatile("lock; bts" suffix " $255,%0" : "+m"(*memory),"=@ccc"(carry) : IMMEDIATE_CLOBBER); \
 VOID_UPDATES(suffix,*memory,index); \
 return flags|((unsigned)carry<<4); \
}
DEFINE_UPDATE(update32,int,"l")
DEFINE_UPDATE(update64,long,"q")
#define TEST_WORDS(type,suffix,width,update) do { \
 static type words[9]; \
 _Pragma("unroll") \
 for(unsigned i=0;i<9;++i) words[i]=(type)((seed+i)*0x9e3779b97f4a7c15UL); \
 type index; \
 type *base=&words[4+(seed&1)]; \
 /* Cover each signed word extent with variable bit positions. */ \
 switch((seed/width)&7) { \
 case 0: index=(type)(seed&(width-1))-(type)(width)*4; flags=update(base,index); break; \
 case 1: index=(type)(seed&(width-1))-(type)(width)*3; flags=update(base,index); break; \
 case 2: index=(type)(seed&(width-1))-(type)(width)*2; flags=update(base,index); break; \
 case 3: index=(type)(seed&(width-1))-(type)(width); flags=update(base,index); break; \
 case 4: index=(type)(seed&(width-1)); flags=update(base,index); break; \
 case 5: index=(type)(seed&(width-1))+(type)(width); flags=update(base,index); break; \
 case 6: index=(type)(seed&(width-1))+(type)(width)*2; flags=update(base,index); break; \
 default: index=(type)(seed&(width-1))+(type)(width)*3; flags=update(base,index); break; \
 } \
 unsigned long digest=0; \
 _Pragma("unroll") \
 for(unsigned i=0;i<9;++i) digest^=(unsigned long)words[i]*(i*17+1); \
 closure_answer.values[0]=(long)(type)index; \
 closure_answer.values[1]=digest; \
 closure_answer.values[2]=flags; \
 closure_answer.values[3]=(unsigned long)words[0]^(unsigned long)words[8]; \
} while(0)
#ifdef LOCKED_BITS_MISALIGNED_DRIVER
struct __attribute__((packed,aligned(8))) misaligned_record {
 unsigned char before;unsigned long value;unsigned char after[7];
};
struct misaligned_record misaligned SEC(".bss.misaligned");
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned char flag;
 asm volatile("lock; btsq $63,%0" : "+m"(misaligned.value),"=@ccc"(flag));
 closure_answer.result=flag;return 0;
}
#else
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511,flags;
#ifdef LOCKED_BITS_DESCRIPTOR_DRIVER
 seed+=request->function?512:0;
 {TEST_WORDS(long,"q",64,update64);}
#else
 if(request->function) {TEST_WORDS(long,"q",64,update64);}
 else {TEST_WORDS(int,"l",32,update32);}
#endif
 closure_answer.result=0;closure_answer.untouched=0;return 0;
}
#endif
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
int main(void) {
 for(unsigned function=0;function<2;++function) for(unsigned seed=0;seed<512;++seed) {
  struct request request={function,seed};write_closure_driver(&request);
  printf("CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,
   closure_answer.result,closure_answer.untouched,closure_answer.values[0],
   closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
 }
 return 0;
}
#endif
