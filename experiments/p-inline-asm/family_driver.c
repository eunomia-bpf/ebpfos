/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");
static unsigned long register_outputs(unsigned long left,unsigned long right,int subtract) {
 volatile unsigned char b;volatile unsigned short w;
 volatile unsigned int l;volatile unsigned long q,identity;
#define OUTPUT(value,type,suffix) do { \
 if(subtract) asm volatile("sub" suffix " %2,%0" : "=rm"(value) : "0"((type)left),"r"((type)right) : "cc"); \
 else asm volatile("add" suffix " %2,%0" : "=rm"(value) : "0"((type)left),"r"((type)right) : "cc"); \
} while(0)
 OUTPUT(b,unsigned char,"b");OUTPUT(w,unsigned short,"w");
 OUTPUT(l,unsigned int,"l");OUTPUT(q,unsigned long,"q");
#undef OUTPUT
 unsigned long direct;unsigned char carry;
 asm volatile("addq %4,%0; movq %0,%1"
  : "=rm"(q),"=r"(direct),"=@ccc"(carry) : "0"(left),"r"(right) : "cc");
 unsigned long sum=left+right;
 asm("" : "=rm"(identity) : "0"(sum));
 volatile struct __attribute__((packed)) {unsigned char guard;unsigned long value;} packed;
 packed.guard=0xa5;
 asm volatile("" : "=rm"(packed.value) : "0"(sum));
 closure_answer.untouched=direct!=sum || q!=sum || identity!=sum || carry!=(sum<left) ||
     packed.guard!=0xa5 || packed.value!=sum;
 return (unsigned long)b ^ ((unsigned long)w<<8) ^ ((unsigned long)l<<24) ^ q ^ identity ^ packed.value;
}
static unsigned long flags(unsigned long left,unsigned long right,int subtract,unsigned long *result) {
 unsigned char f0,f1,f2,f3,f4,f5,f6,f7,f8,f9,f10,f11,f12,f13,f14,f15;
 unsigned long value=left;
 value=left;
 if (subtract)
  asm("subq %5,%4" : "=@cco"(f0), "=@ccno"(f1), "=@ccb"(f2), "=@ccae"(f3), "+a"(value) : "c"(right));
 else
  asm("addq %5,%4" : "=@cco"(f0), "=@ccno"(f1), "=@ccb"(f2), "=@ccae"(f3), "+a"(value) : "c"(right));
 value=left;
 if (subtract)
  asm("subq %5,%4" : "=@cce"(f4), "=@ccne"(f5), "=@ccbe"(f6), "=@cca"(f7), "+a"(value) : "c"(right));
 else
  asm("addq %5,%4" : "=@cce"(f4), "=@ccne"(f5), "=@ccbe"(f6), "=@cca"(f7), "+a"(value) : "c"(right));
 value=left;
 if (subtract)
  asm("subq %5,%4" : "=@ccs"(f8), "=@ccns"(f9), "=@ccp"(f10), "=@ccnp"(f11), "+a"(value) : "c"(right));
 else
  asm("addq %5,%4" : "=@ccs"(f8), "=@ccns"(f9), "=@ccp"(f10), "=@ccnp"(f11), "+a"(value) : "c"(right));
 value=left;
 if (subtract)
  asm("subq %5,%4" : "=@ccl"(f12), "=@ccge"(f13), "=@ccle"(f14), "=@ccg"(f15), "+a"(value) : "c"(right));
 else
  asm("addq %5,%4" : "=@ccl"(f12), "=@ccge"(f13), "=@ccle"(f14), "=@ccg"(f15), "+a"(value) : "c"(right));
 *result=value;
 return (unsigned long)f0<<0|(unsigned long)f1<<1|(unsigned long)f2<<2|(unsigned long)f3<<3|(unsigned long)f4<<4|(unsigned long)f5<<5|(unsigned long)f6<<6|(unsigned long)f7<<7|(unsigned long)f8<<8|(unsigned long)f9<<9|(unsigned long)f10<<10|(unsigned long)f11<<11|(unsigned long)f12<<12|(unsigned long)f13<<13|(unsigned long)f14<<14|(unsigned long)f15<<15;
}
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511;
 unsigned long left=seed<64?1UL<<seed:seed<128?~(1UL<<(seed-64)):
     (seed*0x9e3779b97f4a7c15UL)^0xdeadbeef071a3579UL;
 unsigned long right=seed%4==0?left:seed%4==1?~left:seed%4==2?1UL:(1UL<<63);
 unsigned long result=0;
 closure_answer.result=flags(left,right,request->function!=0,&result);
 unsigned long outputs=register_outputs(left,right,request->function!=0);
 closure_answer.values[0]=left;closure_answer.values[1]=right;
 closure_answer.values[2]=result;closure_answer.values[3]=outputs;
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
