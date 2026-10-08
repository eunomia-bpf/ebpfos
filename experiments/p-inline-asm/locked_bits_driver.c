/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");
#define BIT_OPERATIONS(suffix,word,index) do { \
 asm volatile("lock; bts" suffix " %3,%0" : "+m"(word),"=@ccc"(carry),"=@ccnc"(inverse) : "r"(index) : "memory"); \
 flags=carry|(inverse<<1); \
 asm volatile("lock; btr" suffix " %2,%0" : "+m"(word),"=@ccc"(carry) : "r"(index) : "memory"); \
 flags|=carry<<2; \
 asm volatile("lock; btc" suffix " %2,%0" : "+m"(word),"=@ccnc"(inverse) : "r"(index) : "memory"); \
 flags|=inverse<<3; \
} while(0)
#define TEST_WORDS(type,suffix,width) do { \
 type words[9]; \
 _Pragma("unroll") \
 for(unsigned i=0;i<9;++i) words[i]=(type)((seed+i)*0x9e3779b97f4a7c15UL); \
 type index; \
 /* Cover each signed word extent with variable bit positions. */ \
 switch((seed/width)&7) { \
 case 0: index=(type)(seed&(width-1))-(type)(width)*4; BIT_OPERATIONS(suffix,words[4],index); break; \
 case 1: index=(type)(seed&(width-1))-(type)(width)*3; BIT_OPERATIONS(suffix,words[4],index); break; \
 case 2: index=(type)(seed&(width-1))-(type)(width)*2; BIT_OPERATIONS(suffix,words[4],index); break; \
 case 3: index=(type)(seed&(width-1))-(type)(width); BIT_OPERATIONS(suffix,words[4],index); break; \
 case 4: index=(type)(seed&(width-1)); BIT_OPERATIONS(suffix,words[4],index); break; \
 case 5: index=(type)(seed&(width-1))+(type)(width); BIT_OPERATIONS(suffix,words[4],index); break; \
 case 6: index=(type)(seed&(width-1))+(type)(width)*2; BIT_OPERATIONS(suffix,words[4],index); break; \
 default: index=(type)(seed&(width-1))+(type)(width)*3; BIT_OPERATIONS(suffix,words[4],index); break; \
 } \
 /* Immediate indices wrap within one word; they do not span the array. */ \
 asm volatile("lock; bts" suffix " $255,%0" : "+m"(words[4]),"=@ccc"(carry) : : "memory"); \
 flags|=carry<<4; \
 unsigned long digest=0; \
 _Pragma("unroll") \
 for(unsigned i=0;i<9;++i) digest^=(unsigned long)words[i]*(i*17+1); \
 closure_answer.values[0]=(long)(type)index; \
 closure_answer.values[1]=digest; \
 closure_answer.values[2]=flags; \
 closure_answer.values[3]=(unsigned long)words[0]^(unsigned long)words[8]; \
} while(0)
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511,flags;
 unsigned char carry,inverse;
 if(request->function) {TEST_WORDS(long,"q",64);}
 else {TEST_WORDS(int,"l",32);}
 closure_answer.result=0;closure_answer.untouched=0;return 0;
}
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
