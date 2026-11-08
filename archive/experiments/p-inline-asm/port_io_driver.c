/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#include <sys/io.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");
/* One hardware instruction family: the test device's 32-bit port register
 * exposes partial writes, untouched neighboring bytes and read widths. */
#define ACCESS_BYTE asm volatile("cmpq %5,%0; outb %%al,%%dx; inb %%dx,%%al; setc %1; setz %2; sets %3" : "+a"(state),"=q"(carry),"=q"(zero),"=q"(sign) : "d"(port),"r"(compare) : "cc","memory")
#define ACCESS_WORD asm volatile("cmpq %5,%0; outw %%ax,%%dx; inw %%dx,%%ax; setc %1; setz %2; sets %3" : "+a"(state),"=q"(carry),"=q"(zero),"=q"(sign) : "d"(port),"r"(compare) : "cc","memory")
#define ACCESS_LONG asm volatile("cmpq %5,%0; outl %%eax,%%dx; inl %%dx,%%eax; setc %1; setz %2; sets %3" : "+a"(state),"=q"(carry),"=q"(zero),"=q"(sign) : "d"(port),"r"(compare) : "cc","memory")
#ifdef IMMEDIATE_PORTS
#define IMMEDIATE_ACCESS(suffix,accumulator,number) asm volatile("cmpq %5,%0; out" suffix " %%" accumulator ",%6; in" suffix " %6,%%" accumulator "; setc %1; setz %2; sets %3" : "+a"(state),"=q"(carry),"=q"(zero),"=q"(sign),"+d"(dx) : "r"(compare),"i"(number) : "cc","memory")
#endif
SEC("syscall") __attribute__((noinline)) int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511,width=seed%3;
 unsigned short base=request->function?0xe8:0xe0;
 unsigned short port=base+(width==0?((seed>>3)&3):width==1?((seed>>3)%3):0);
 unsigned initial=0xfedcba98U^(seed*0x9e3779b9U),observed;
 unsigned long state=0x9abcdef012345678UL^(seed*0x100010101UL);
 if(seed<4)state=seed==0?0:seed==1?~0UL:seed==2?0x8000000000000000UL:0x7fffffffffffffffUL;
 unsigned long compare=(seed&1)?state:state+((seed&2)?1UL:~0UL);
 unsigned char carry,zero,sign;
 unsigned unchanged=0;
 asm volatile("outl %%eax,%%dx" : : "a"(initial),"d"(base) : "memory");
#ifdef IMMEDIATE_PORTS
 if(request->function) {
  unsigned long dx=0xdeadbeefcafebabeUL^(seed*0x100010101UL),before=dx;
  if(width==0) {
   switch(port) {
    case 0xe8: IMMEDIATE_ACCESS("b","al",0xe8);break;
    case 0xe9: IMMEDIATE_ACCESS("b","al",0xe9);break;
    case 0xea: IMMEDIATE_ACCESS("b","al",0xea);break;
    default: IMMEDIATE_ACCESS("b","al",0xeb);break;
   }
  } else if(width==1) {
   switch(port) {
    case 0xe8: IMMEDIATE_ACCESS("w","ax",0xe8);break;
    case 0xe9: IMMEDIATE_ACCESS("w","ax",0xe9);break;
    default: IMMEDIATE_ACCESS("w","ax",0xea);break;
   }
  } else {IMMEDIATE_ACCESS("l","eax",0xe8);}
  unchanged=dx!=before;
 } else
#endif
 {
 if(width==0){ACCESS_BYTE;}
 else if(width==1){ACCESS_WORD;}
 else {ACCESS_LONG;}
 }
 asm volatile("inl %%dx,%%eax" : "=a"(observed) : "d"(base) : "memory");
 closure_answer.values[0]=state;
 closure_answer.values[1]=observed;
 closure_answer.values[2]=carry|(zero<<1)|(sign<<2);
 closure_answer.values[3]=initial;
 closure_answer.result=0;closure_answer.untouched=unchanged;
 return 0;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
int main(void) {
 if(ioperm(0xe0,12,1)){perror("ioperm");return 1;}
 for(unsigned function=0;function<2;++function)for(unsigned seed=0;seed<512;++seed) {
  struct request request={function,seed};write_closure_driver(&request);
  printf("CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,
   closure_answer.result,closure_answer.untouched,closure_answer.values[0],
   closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
 }
 return 0;
}
#endif
