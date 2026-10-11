/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");
static unsigned char bytes[24];
#if defined(MEMORY_LOGICAL_NULL_DRIVER)
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned char *word=(void *)0;
 asm volatile("lock xorb $1,%0":"+m"(*word)::"memory","cc");return 0;
}
#elif defined(MEMORY_LOGICAL_BOUNDS_DRIVER)
SEC("syscall") int write_closure_driver(const struct request *request) {
 asm volatile("lock xorw $1,%0":"+m"(*(unsigned short *)(bytes+23))::"memory","cc");return 0;
}
#else
#define UPDATE(type,suffix,constraint) do { \
 type *word=(type *)(bytes+offset);type mask=(type)right; \
 switch(variant) { \
 case 0:asm volatile("lock xor" suffix " %2,%0":"+m"(*word),"=@ccs"(sign):constraint(mask):"memory","cc");break; \
 case 1:asm volatile("lock xor" suffix " $-1,%0":"+m"(*word),"=@ccns"(sign)::"memory","cc");break; \
 case 2:asm volatile("lock xor" suffix " $0,%0":"+m"(*word)::"memory","cc");break; \
 default:asm volatile(".pushsection .smp_locks,\"a\"\n.balign 4\n.long 671f-.\n.popsection\n671: lock xor" suffix " %" suffix "2,%1":"=@ccs"(sign),"=m"(*word):"i"((unsigned)128),"m"(*word):"memory","cc");break; \
 } \
} while(0)
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511,half=request->function&1;
 unsigned char sign=0;
 unsigned offset=1+((seed>>4)&7),variant=(seed>>2)&3;
 unsigned long left=(seed*0x9e3779b97f4a7c15UL)^0xdeadbeef071a3579UL;
 unsigned long right=seed%4==0?left:seed%4==1?~left:seed%4==2?0:1UL<<63;
 _Pragma("unroll")
 for(unsigned i=0;i<24;++i)bytes[i]=(i*17+seed)^0xa5;
 _Pragma("unroll")
 for(unsigned i=0;i<8;++i)bytes[offset+i]=left>>(8*i);
 if(half)UPDATE(unsigned short,"w","r");else UPDATE(unsigned char,"b","q");
 unsigned long low=0,middle=0,high=0;
 _Pragma("unroll")
 for(unsigned i=0;i<8;++i){low|=(unsigned long)bytes[i]<<(8*i);middle|=(unsigned long)bytes[8+i]<<(8*i);high|=(unsigned long)bytes[16+i]<<(8*i);}
 closure_answer.result=sign;closure_answer.untouched=0;
 closure_answer.values[0]=left;closure_answer.values[1]=low;
 closure_answer.values[2]=middle;closure_answer.values[3]=high;
 return 0;
}
#endif
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
int main(void) {
 for(unsigned function=0;function<2;++function)for(unsigned seed=0;seed<512;++seed){
  struct request request={function,seed};write_closure_driver(&request);
  printf("CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,closure_answer.result,
   closure_answer.untouched,closure_answer.values[0],closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
 }
 return 0;
}
#endif
