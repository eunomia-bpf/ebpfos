/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
/* Test driver; the two scheduler function definitions come from canonical IR. */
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
extern int sched_core_priority;
extern unsigned long __per_cpu_offset[8];
extern int arch_asym_cpu_priority(int cpu);
extern void sched_set_itmt_core_prio(int priority,int cpu);
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[8];};
struct answer closure_answer SEC(".bss.answer");
static __attribute__((noinline)) unsigned current_priority(void) {
 unsigned value;
 __asm__ volatile("movl %%gs:%1,%0":"=r"(value):"m"(sched_core_priority));return value;
}
static __attribute__((noinline)) void current_priority_write(unsigned value) {
 __asm__ volatile("movl %1,%%gs:%0":"=m"(sched_core_priority):"r"(value):"memory");
}
#ifdef NATIVE_ORACLE
#define DRIVER_SEC __attribute__((used))
#else
#define DRIVER_SEC SEC("syscall")
#endif
DRIVER_SEC int write_closure_driver(const struct request *request) {
#ifdef U_UNBOUNDED_CPU
 unsigned cpu=request->function>>1;
#else
 unsigned cpu=(request->function>>1)&3;
#endif
 unsigned remote=(cpu+1)&3,seed=request->seed&511;
 unsigned value=0x9e3779b9U*(seed+1);
 if(seed<32)value=1U<<seed;
 if(request->function&1)value=~value;
 closure_answer.values[0]=current_priority();
 closure_answer.values[1]=(unsigned)arch_asym_cpu_priority(cpu);
 closure_answer.values[2]=(unsigned)arch_asym_cpu_priority(remote);
 sched_set_itmt_core_prio(value,cpu);
 closure_answer.values[3]=current_priority();
 current_priority_write(~value);
 closure_answer.values[4]=(unsigned)arch_asym_cpu_priority(cpu);
 sched_set_itmt_core_prio(value^0x80000000U,remote);
 closure_answer.values[5]=(unsigned)arch_asym_cpu_priority(remote);
 closure_answer.values[6]=(unsigned)arch_asym_cpu_priority(cpu);
 closure_answer.values[7]=current_priority();
 closure_answer.result=0;closure_answer.untouched=0;return 0;
}
#ifndef NATIVE_ORACLE
char percpu_selection_license[] SEC("license")="GPL";
#else
int main(void) {
 int *instances=aligned_alloc(64,4*64);
 if(!instances)return 1;
 for(unsigned cpu=0;cpu<4;++cpu) {
  int *instance=(int *)((char *)instances+64*cpu);*instance=sched_core_priority;
  __per_cpu_offset[cpu]=(unsigned long)instance-(unsigned long)&sched_core_priority;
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
