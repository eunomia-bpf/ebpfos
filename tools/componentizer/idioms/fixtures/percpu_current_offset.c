/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
/* Linux arch_raw_cpu_ptr form; current, explicit and GS views share state. */
#ifdef NATIVE_ORACLE
#define _GNU_SOURCE
#include <asm/prctl.h>
#include <sched.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/syscall.h>
#include <unistd.h>
#endif
#define SEC(name) __attribute__((section(name),used))
#ifdef NATIVE_ORACLE
#define DRIVER_SEC __attribute__((used))
#else
#define DRIVER_SEC SEC("syscall")
#endif
struct cpu_state { unsigned word; unsigned long wide; };
_Alignas(64) struct cpu_state state SEC(".data..percpu")={0x80000001,0x8000000000000001UL};
unsigned long this_cpu_off SEC(".data..percpu");
unsigned long __per_cpu_offset[8];
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[8];};
struct answer closure_answer SEC(".bss.answer");
#define CURRENT_ADDRESS(field,type) \
 unsigned long offset; __asm__("movq %%gs:%1,%0":"=r"(offset):"m"(this_cpu_off)); \
 volatile type *address=(volatile type *)(offset+(unsigned long)&state.field)
static __attribute__((noinline)) unsigned current_read32(void) {
 CURRENT_ADDRESS(word,unsigned);return *address;
}
static __attribute__((noinline)) unsigned long current_read64(void) {
 CURRENT_ADDRESS(wide,unsigned long);return *address;
}
static __attribute__((noinline)) void current_write32(unsigned value) {
 CURRENT_ADDRESS(word,unsigned);*address=value;
}
static __attribute__((noinline)) void current_write64(unsigned long value) {
 CURRENT_ADDRESS(wide,unsigned long);*address=value;
}
static __attribute__((noinline)) unsigned gs_read32(void) {
 unsigned value;__asm__ volatile("movl %%gs:%1,%0":"=r"(value):"m"(state.word));return value;
}
static __attribute__((noinline)) unsigned long gs_read64(void) {
 unsigned long value;__asm__ volatile("movq %%gs:%1,%0":"=r"(value):"m"(state.wide));return value;
}
static __attribute__((noinline)) unsigned remote_read(unsigned cpu) {
 return *(volatile unsigned *)(__per_cpu_offset[cpu]+(unsigned long)&state.word);
}
DRIVER_SEC int write_closure_driver(const struct request *request) {
 unsigned cpu=(request->function>>1)&3,seed=request->seed&511;
 unsigned long value=0x9e3779b97f4a7c15UL*(seed+1);
 if(seed<64)value=1UL<<seed;
 if(request->function&1)value=~value;
 closure_answer.values[0]=current_read32();closure_answer.values[1]=current_read64();
 closure_answer.values[2]=remote_read((cpu+1)&3);
 current_write32(value);current_write64(~value);
 closure_answer.values[3]=current_read32();closure_answer.values[4]=current_read64();
 closure_answer.values[5]=gs_read32();closure_answer.values[6]=gs_read64();
 closure_answer.values[7]=remote_read((cpu+1)&3);
 closure_answer.result=0;closure_answer.untouched=0;return 0;
}
#ifndef NATIVE_ORACLE
char percpu_current_offset_license[] SEC("license")="GPL";
#else
int main(void) {
 unsigned long low=(unsigned long)&state,high=low+sizeof(state);
 if((unsigned long)&this_cpu_off<low)low=(unsigned long)&this_cpu_off;
 if((unsigned long)&this_cpu_off+sizeof(this_cpu_off)>high)high=(unsigned long)&this_cpu_off+sizeof(this_cpu_off);
 unsigned long stride=(high-low+63)&~63UL;
 char *instances=aligned_alloc(64,4*stride);if(!instances)return 1;
 for(unsigned cpu=0;cpu<4;++cpu) {
  unsigned long offset=(unsigned long)(instances+cpu*stride)-low;
  *(struct cpu_state *)(offset+(unsigned long)&state)=state;
  *(unsigned long *)(offset+(unsigned long)&this_cpu_off)=offset;
  __per_cpu_offset[cpu]=offset;
 }
 for(unsigned cpu=0;cpu<4;++cpu) {
  cpu_set_t affinity;CPU_ZERO(&affinity);CPU_SET(cpu,&affinity);
  if(sched_setaffinity(0,sizeof(affinity),&affinity))return 2;
  if(syscall(SYS_arch_prctl,ARCH_SET_GS,__per_cpu_offset[cpu]))return 3;
  for(unsigned variant=0;variant<2;++variant)for(unsigned seed=0;seed<512;++seed) {
   unsigned function=2*cpu+variant;
   struct request request={function,seed};if(write_closure_driver(&request))return 4;
   printf("CASE %u %u %d %u",function,seed,closure_answer.result,closure_answer.untouched);
   for(unsigned i=0;i<8;++i)printf(" %lu",closure_answer.values[i]);puts("");
  }
 }
 return 0;
}
#endif
