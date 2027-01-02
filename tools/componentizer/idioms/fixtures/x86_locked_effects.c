/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#include <pthread.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request { unsigned function,seed; };
struct answer { int result; unsigned untouched; unsigned long values[40]; };
struct answer closure_answer SEC(".bss.answer");
struct race_state { long zero,sign; unsigned long zero_hits,sign_hits; };
struct race_state race SEC(".data.race")={20000,20000,0,0};
#define BINARY(name,type,op,suffix,flag) \
 __attribute__((noinline)) static unsigned char name(type * __attribute__((align_value(sizeof(type)))) pointer,type operand){ \
 unsigned char result; \
 __asm__ volatile("lock " op suffix " %2,%0":"+m"(*pointer),"=@cc" flag(result):"er"(operand):"memory");return result;}
#define UNARY(name,type,op,suffix,flag) \
 __attribute__((noinline)) static unsigned char name(type * __attribute__((align_value(sizeof(type)))) pointer){ \
 unsigned char result; \
 __asm__ volatile("lock " op suffix " %0":"+m"(*pointer),"=@cc" flag(result)::"memory");return result;}
#define OPERATIONS(type,width,suffix) \
 BINARY(add##width##_e,type,"add",suffix,"e") BINARY(add##width##_s,type,"add",suffix,"s") \
 BINARY(sub##width##_e,type,"sub",suffix,"e") BINARY(sub##width##_s,type,"sub",suffix,"s") \
 BINARY(or##width##_e,type,"or",suffix,"e") BINARY(or##width##_s,type,"or",suffix,"s") \
 UNARY(inc##width##_e,type,"inc",suffix,"e") UNARY(inc##width##_s,type,"inc",suffix,"s") \
 UNARY(dec##width##_e,type,"dec",suffix,"e") UNARY(dec##width##_s,type,"dec",suffix,"s")
OPERATIONS(unsigned,32,"l")
OPERATIONS(unsigned long,64,"q")
static const unsigned long edges[8]={0,1,0xffffffffUL,0x7fffffffUL,0x80000000UL,
 0x7fffffffffffffffUL,0x8000000000000000UL,~0UL};
#define RECORD_BINARY(name,type) do {type value=initial;unsigned char flag=name(&value,operand);closure_answer.values[index++]=value;closure_answer.values[index++]=flag;}while(0)
#define RECORD_UNARY(name,type) do {type value=initial;unsigned char flag=name(&value);closure_answer.values[index++]=value;closure_answer.values[index++]=flag;}while(0)
#define RECORD(type,width) \
 RECORD_BINARY(add##width##_e,type);RECORD_BINARY(add##width##_s,type); \
 RECORD_BINARY(sub##width##_e,type);RECORD_BINARY(sub##width##_s,type); \
 RECORD_BINARY(or##width##_e,type);RECORD_BINARY(or##width##_s,type); \
 RECORD_UNARY(inc##width##_e,type);RECORD_UNARY(inc##width##_s,type); \
 RECORD_UNARY(dec##width##_e,type);RECORD_UNARY(dec##width##_s,type)
SEC("syscall") int write_closure_driver(const struct request *request){
 if(request->function==2){
  unsigned long zero=dec64_e((unsigned long *)&race.zero),sign=dec64_s((unsigned long *)&race.sign);
  __atomic_fetch_add(&race.zero_hits,zero,__ATOMIC_SEQ_CST);
  __atomic_fetch_add(&race.sign_hits,sign,__ATOMIC_SEQ_CST);
  return 0;
 }
 unsigned seed=request->seed&511,index=0;
 unsigned long initial=(0x9e3779b97f4a7c15UL+seed*0x2545f4914f6cdd1dUL)^((unsigned long)seed<<32);
 unsigned long operand=initial^((initial<<17)|(initial>>47));
 if(seed<64){initial=edges[seed&7];operand=edges[(seed>>3)&7];}
 if(request->function&1){initial=~initial;operand=~operand;}
 RECORD(unsigned,32);RECORD(unsigned long,64);
 closure_answer.result=0;closure_answer.untouched=0;return 0;
}
#ifndef NATIVE_ORACLE
char locked_license[] SEC("license")="GPL";
#else
static void *worker(void *unused){(void)unused;struct request request={2,0};for(unsigned i=0;i<10000;i++)if(write_closure_driver(&request))return (void *)1;return 0;}
int main(void){for(unsigned function=0;function<2;function++)for(unsigned seed=0;seed<512;seed++){
 struct request request={function,seed};if(write_closure_driver(&request))return 1;
 printf("CASE %u %u %d %u",function,seed,closure_answer.result,closure_answer.untouched);
 for(unsigned i=0;i<40;i++)printf(" %lu",closure_answer.values[i]);puts("");
 }
 pthread_t threads[4];for(unsigned i=0;i<4;i++)if(pthread_create(&threads[i],0,worker,0))return 2;
 for(unsigned i=0;i<4;i++){void *result;if(pthread_join(threads[i],&result)||result)return 3;}
 printf("CONCURRENT zero=%ld sign=%ld zero_hits=%lu sign_hits=%lu\n",race.zero,race.sign,race.zero_hits,race.sign_hits);
 return race.zero!=-20000 || race.sign!=-20000 || race.zero_hits!=1 || race.sign_hits!=20000;
}
#endif
