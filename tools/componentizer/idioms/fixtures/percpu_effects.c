/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
#ifdef NATIVE_ORACLE
#define _GNU_SOURCE
#include <asm/prctl.h>
#include <sched.h>
#include <stdio.h>
#include <stdlib.h>
#include <signal.h>
#include <ucontext.h>
#include <sys/syscall.h>
#include <unistd.h>
#endif
#define SEC(name) __attribute__((section(name),used))
#ifdef NATIVE_ORACLE
// A native ELF section named "syscall" would satisfy the unresolved libc
// syscall symbol with the start of that section, instead of libc's wrapper.
#define DRIVER_SEC __attribute__((used))
#else
#define DRIVER_SEC SEC("syscall")
#endif
struct cpu_state { unsigned char byte; unsigned short half; unsigned word; unsigned long wide; };
_Alignas(64) struct cpu_state state SEC(".data..percpu")={0x81,0x8001,0x80000001,0x8000000000000001UL};
unsigned long __per_cpu_offset[8];
struct request {unsigned function,seed;};
#ifdef U_LOCAL_BITS
#define VALUE_WORDS 32
#elif defined(U_LOCAL_CMPXCHG)
#define VALUE_WORDS 56
#elif defined(U_LOCAL_ARITHMETIC)
#define VALUE_WORDS 32
#else
#define VALUE_WORDS 16
#endif
struct answer {int result;unsigned untouched;unsigned long values[VALUE_WORDS];};
struct answer closure_answer SEC(".bss.answer");
#define LOAD(name,type,field,suffix,constraint) \
 static __attribute__((noinline)) type name(void){type value; \
 __asm__ volatile("mov" suffix " %%gs:%1,%0":"=" constraint(value):"m"(state.field));return value;}
#define STORE(name,type,field,suffix,constraint) \
 static __attribute__((noinline)) void name(type value){ \
 __asm__ volatile("mov" suffix " %1,%%gs:%0":"=m"(state.field):constraint(value):"memory");}
LOAD(read8,unsigned char,byte,"b","q") LOAD(read16,unsigned short,half,"w","r")
LOAD(read32,unsigned,word,"l","r") LOAD(read64,unsigned long,wide,"q","r")
STORE(write8,unsigned char,byte,"b","q") STORE(write16,unsigned short,half,"w","r")
STORE(write32,unsigned,word,"l","r") STORE(write64,unsigned long,wide,"q","r")
#define ATOMICS(type,width,field,suffix) \
 static __attribute__((noinline)) type add##width(type value){ \
 __asm__ volatile("lock xadd" suffix " %0,%%gs:%1":"+r"(value),"+m"(state.field)::"memory");return value;} \
 static __attribute__((noinline)) type compare##width(type expected,type desired){ \
 __asm__ volatile("lock cmpxchg" suffix " %2,%%gs:%1":"+a"(expected),"+m"(state.field):"r"(desired):"memory");return expected;}
ATOMICS(unsigned,32,word,"l") ATOMICS(unsigned long,64,wide,"q")
#ifdef U_LOCAL_ARITHMETIC
#define LOCAL_ARITHMETIC(type,width,field,suffix) \
 static __attribute__((noinline)) void inc##width(void){ \
 __asm__("inc" suffix " %%gs:%0":"=m"(state.field):"m"(state.field));} \
 static __attribute__((noinline)) unsigned char deczero##width(void){unsigned char flag; \
 __asm__ volatile("dec" suffix " %%gs:%0":"=m"(state.field),"=@ccz"(flag):"m"(state.field):"memory");return flag;} \
 static __attribute__((noinline)) unsigned char addsign##width(type value){unsigned char flag; \
 __asm__ volatile("add" suffix " %2,%%gs:%0":"=m"(state.field),"=@ccs"(flag):"ri"(value),"m"(state.field):"memory");return flag;} \
 static __attribute__((noinline)) void sub##width(type value){ \
 __asm__ volatile("sub" suffix " %1,%%gs:%0":"=m"(state.field):"ri"(value),"m"(state.field):"memory");}
LOCAL_ARITHMETIC(unsigned,32,word,"l") LOCAL_ARITHMETIC(unsigned long,64,wide,"q")
#define LOCAL_XADD(type,width,field,suffix) \
 static __attribute__((noinline)) type localadd##width(type value){ \
 __asm__ volatile("xadd" suffix " %0,%%gs:%1":"+r"(value),"+m"(state.field)::"memory");return value;}
LOCAL_XADD(unsigned,32,word,"l") LOCAL_XADD(unsigned long,64,wide,"q")
#define ORDINARY_XADD(type,width,suffix,slot) \
 static __attribute__((noinline)) type ordinaryadd##width(type initial,type delta){ \
 type word=initial; \
 __asm__ volatile("xadd" suffix " %0,%1":"+r"(delta),"+m"(word)::"memory"); \
 closure_answer.values[slot]=word;return delta;}
ORDINARY_XADD(unsigned,32,"l",29) ORDINARY_XADD(unsigned long,64,"q",31)
#ifdef U_LOCAL_CMPXCHG
#define LOCAL_COMPARE(type,width,field,suffix) \
 static __attribute__((noinline)) type localcompare##width(type expected,type desired,unsigned char *flag){ \
 __asm__ volatile("cmpxchg" suffix " %3,%%gs:%2":"=@ccz"(*flag),"+a"(expected),"+m"(state.field):"r"(desired):"memory");return expected;}
LOCAL_COMPARE(unsigned,32,word,"l") LOCAL_COMPARE(unsigned long,64,wide,"q")
#define ORDINARY_COMPARE(type,name,suffix,slot) \
 static __attribute__((noinline)) type name(type initial,type expected,type desired){ \
 type word=initial;unsigned char flag; \
 __asm__ volatile("cmpxchg" suffix " %3,%1":"=@ccz"(flag),"+m"(word),"+a"(expected):"r"(desired):"memory"); \
 closure_answer.values[slot+1]=word;closure_answer.values[slot+2]=flag;return expected;}
ORDINARY_COMPARE(unsigned,ordinarycompare32success,"l",44)
ORDINARY_COMPARE(unsigned,ordinarycompare32failure,"l",47)
ORDINARY_COMPARE(unsigned long,ordinarycompare64success,"q",50)
ORDINARY_COMPARE(unsigned long,ordinarycompare64failure,"q",53)
#endif
#endif
#ifdef U_LOCAL_BITS
#define LOCAL_BITS(type,width,field,suffix,constraint) \
 static __attribute__((noinline)) void and##width(type mask){ \
 __asm__ volatile("and" suffix " %1,%%gs:%0":"=m"(state.field):constraint(mask),"m"(state.field));} \
 static __attribute__((noinline)) void or##width(type mask){ \
 __asm__ volatile("or" suffix " %1,%%gs:%0":"=m"(state.field):constraint(mask),"m"(state.field));} \
 static __attribute__((noinline)) void andimm##width(void){ \
 __asm__ volatile("and" suffix " %1,%%gs:%0":"=m"(state.field):"i"((type)0x75),"m"(state.field));} \
 static __attribute__((noinline)) void orimm##width(void){ \
 __asm__ volatile("or" suffix " %1,%%gs:%0":"=m"(state.field):"i"((type)-128),"m"(state.field));}
LOCAL_BITS(unsigned char,8,byte,"b","qi")
LOCAL_BITS(unsigned short,16,half,"w","ri")
LOCAL_BITS(unsigned,32,word,"l","ri")
LOCAL_BITS(unsigned long,64,wide,"q","re")
#endif
DRIVER_SEC int write_closure_driver(const struct request *request){
 unsigned seed=request->seed & 511;
 unsigned long value=(0x9e3779b97f4a7c15UL*(seed+1)) ^ ((unsigned long)request->function<<48);
 if(seed<64)value=1UL<<seed;
 if(request->function&1)value=~value;
 closure_answer.values[0]=read8();closure_answer.values[1]=read16();
 closure_answer.values[2]=read32();closure_answer.values[3]=read64();
 write8(value);write16(value);write32(value);write64(value);
 closure_answer.values[4]=read8();closure_answer.values[5]=read16();
 closure_answer.values[6]=read32();closure_answer.values[7]=read64();
 closure_answer.values[8]=add32(1);closure_answer.values[9]=add64(~0UL);
 closure_answer.values[10]=compare32((unsigned)value+1,(unsigned)~value);
 closure_answer.values[11]=compare64(value-1,~value);
 closure_answer.values[12]=compare32((unsigned)value,123); // mismatch retains the old word
 closure_answer.values[13]=compare64(value,123);
 closure_answer.values[14]=read32();closure_answer.values[15]=read64();
#ifdef U_LOCAL_ARITHMETIC
 inc32();inc64();
 closure_answer.values[16]=deczero32();closure_answer.values[17]=deczero64();
 closure_answer.values[18]=addsign32(value);closure_answer.values[19]=addsign64(value);
 sub32(value);sub64(value);
 closure_answer.values[20]=read32();closure_answer.values[21]=read64();
 write32(0);write64(0);inc32();inc64();
 closure_answer.values[22]=deczero32();closure_answer.values[23]=deczero64();
 write32((unsigned)~value);write64(value^0x9e3779b97f4a7c15UL);
 closure_answer.values[24]=localadd32(value);closure_answer.values[25]=localadd64(value);
 closure_answer.values[26]=read32();closure_answer.values[27]=read64();
 closure_answer.values[28]=ordinaryadd32((unsigned)~value,(unsigned)value);
 closure_answer.values[30]=ordinaryadd64(value^0x9e3779b97f4a7c15UL,value);
#ifdef U_LOCAL_CMPXCHG
 unsigned char flag=0;
 write32(value);write64(value);
 closure_answer.values[32]=localcompare32(value,~value,&flag);
 closure_answer.values[33]=flag;closure_answer.values[34]=read32();
 closure_answer.values[35]=localcompare32(value,123,&flag);
 closure_answer.values[36]=flag;closure_answer.values[37]=read32();
 closure_answer.values[38]=localcompare64(value,~value,&flag);
 closure_answer.values[39]=flag;closure_answer.values[40]=read64();
 closure_answer.values[41]=localcompare64(value,123,&flag);
 closure_answer.values[42]=flag;closure_answer.values[43]=read64();
 closure_answer.values[44]=ordinarycompare32success(value,value,~value);
 closure_answer.values[47]=ordinarycompare32failure(value,value^1,~value);
 closure_answer.values[50]=ordinarycompare64success(value,value,~value);
 closure_answer.values[53]=ordinarycompare64failure(value,value^1,~value);
#endif
#endif
#ifdef U_LOCAL_BITS
#define EXERCISE_BITS(width,slot) \
 write##width(~value);and##width(value^0x9e3779b97f4a7c15UL); \
 closure_answer.values[slot]=read##width();or##width(value); \
 closure_answer.values[slot+1]=read##width();andimm##width(); \
 closure_answer.values[slot+2]=read##width();orimm##width(); \
 closure_answer.values[slot+3]=read##width();
 EXERCISE_BITS(8,16) EXERCISE_BITS(16,20) EXERCISE_BITS(32,24) EXERCISE_BITS(64,28)
#undef EXERCISE_BITS
#endif
 closure_answer.result=0;closure_answer.untouched=0;return 0;
}
#ifndef NATIVE_ORACLE
char percpu_license[] SEC("license")="GPL";
#else
static void fault(int sig,siginfo_t *info,void *context){
 ucontext_t *machine=context;
 fprintf(stderr,"FAULT signal=%d address=%p ip=%llx\n",sig,info->si_addr,
         (unsigned long long)machine->uc_mcontext.gregs[REG_RIP]);_Exit(5);
}
int main(void){
 struct sigaction handler={.sa_sigaction=fault,.sa_flags=SA_SIGINFO};
 sigaction(SIGSEGV,&handler,NULL);
 struct cpu_state *instances=aligned_alloc(64,64*4);
 if(!instances)return 1;
 for(unsigned cpu=0;cpu<4;cpu++)*(struct cpu_state *)((char *)instances+64*cpu)=state;
 for(unsigned cpu=0;cpu<4;cpu++){
  cpu_set_t affinity;CPU_ZERO(&affinity);CPU_SET(cpu,&affinity);
  if(sched_setaffinity(0,sizeof(affinity),&affinity))return 2;
  struct cpu_state *instance=(struct cpu_state *)((char *)instances+64*cpu);
  unsigned long base=(unsigned long)instance-(unsigned long)&state;
  if(syscall(SYS_arch_prctl,ARCH_SET_GS,base))return 3;
  unsigned long actual=0;
  if(syscall(SYS_arch_prctl,ARCH_GET_GS,&actual) || actual!=base)return 6;
  fflush(stdout);
  fprintf(stderr,"CPU_INSTANCE cpu=%u source=%p storage=%p GS=%lx\n",cpu,&state,instance,actual);
  for(unsigned variant=0;variant<2;variant++)for(unsigned seed=0;seed<512;seed++){
   unsigned function=2*cpu+variant;
   struct request request={function,seed};if(write_closure_driver(&request))return 4;
   printf("CASE %u %u %d %u",function,seed,closure_answer.result,closure_answer.untouched);
   for(unsigned i=0;i<VALUE_WORDS;i++)printf(" %lu",closure_answer.values[i]);puts("");
  }
 }
 return 0;
}
#endif
