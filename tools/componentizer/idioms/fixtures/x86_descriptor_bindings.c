/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request { unsigned function,seed; };
struct answer { int result; unsigned untouched; unsigned long values[5]; };
struct answer closure_answer SEC(".bss.answer");
static __attribute__((noinline)) void cpu_words(unsigned leaf,unsigned subleaf,unsigned *words) {
  unsigned a,b,c,d;
  __asm__ volatile("cpuid":"=a"(a),"=b"(b),"=c"(c),"=d"(d):"0"(leaf),"2"(subleaf));
  words[0]=a;words[1]=b;words[2]=c;words[3]=d;
}
static __attribute__((noinline)) unsigned long interrupt_flag(void) {
  unsigned long flags;
  __asm__ volatile("pushfq; popq %0":"=r"(flags)::"memory");
  /* IF and the architecturally fixed bit: arithmetic flags at a call boundary
   * are unspecified, so they are not a cross-execution oracle. */
  return flags & 0x202;
}
SEC("syscall") int write_closure_driver(const struct request *request) {
  unsigned seed=request->seed & 511,words[4];
  unsigned leaf;
  switch(seed&7) {
    case 0:leaf=0;break;case 1:leaf=1;break;case 2:leaf=7;break;
    case 3:leaf=0x80000000;break;case 4:leaf=0x80000001;break;
    case 5:leaf=0x80000002;break;case 6:leaf=0x80000003;break;
    default:leaf=0x80000004;break;
  }
  cpu_words(leaf,leaf==7 ? (request->function&1) : 0,words);
  /* APIC ID is a CPU identity rather than an instruction semantic difference;
   * exclude it when comparing separate guests. */
  if(leaf==1)words[1]&=0xffffff;
  for(unsigned i=0;i<4;i++)closure_answer.values[i]=words[i];
  closure_answer.values[4]=interrupt_flag();
  closure_answer.result=0;closure_answer.untouched=0;return 0;
}
#ifndef NATIVE_ORACLE
char descriptor_license[] SEC("license")="GPL";
#else
int main(void) {
  for(unsigned function=0;function<2;function++)for(unsigned seed=0;seed<512;seed++) {
    struct request request={function,seed};if(write_closure_driver(&request))return 1;
    printf("CASE %u %u %d %u",function,seed,closure_answer.result,closure_answer.untouched);
    for(unsigned i=0;i<5;i++)printf(" %lu",closure_answer.values[i]);puts("");
  }
  return 0;
}
#endif
