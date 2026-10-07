/* SPDX-License-Identifier: GPL-2.0-only */
/* Private fixtures; all three original Linux bodies are linked from source IR. */
#include "types.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name), used))
_Static_assert(sizeof(struct minmax)==SOURCE_SIZE_minmax,"source layout");
_Static_assert(__builtin_offsetof(struct minmax,s)==SOURCE_OFFSET_minmax_s,"source member");
_Static_assert(sizeof(((struct minmax *)0)->s[0])==8,"sample layout");
extern unsigned int minmax_running_max(struct minmax *,unsigned int,unsigned int,unsigned int);
extern unsigned int minmax_running_min(struct minmax *,unsigned int,unsigned int,unsigned int);
struct request { unsigned int function,seed; };
struct answer { int result; unsigned int untouched,states[8][7]; };
struct answer closure_answer SEC(".bss.answer");
static struct { unsigned long before; struct minmax m; unsigned long after; } storage;
static const unsigned int windows[]={0,1,4,16,255,65536,0x7fffffffU,0xffffffffU};
SEC("syscall") int write_closure_driver(const struct request *request)
{
  unsigned int seed=request->seed&511;
  unsigned int win=windows[seed&7];
  unsigned int time=seed&256 ? 0xfffffff0U : (seed>>3)*11;
  unsigned int value=seed&128 ? 0xfffffff0U : seed>>2;
  storage.before=0x123456789abcdef0UL; storage.after=0xfedcba9876543210UL;
  for (unsigned int i=0;i<3;++i) {
    storage.m.s[i].t=time+i*(seed&32 ? win/4 : 0);
    storage.m.s[i].v=value+i*(seed&64 ? 7 : 0);
  }
  for (unsigned int step=0;step<8;++step) {
    unsigned int t=time+step*(seed&16 ? win/2+1 : 1);
    unsigned int meas=seed&8 ? value-step*3 : value+step*3;
    unsigned int result;
    if (request->function==0) result=minmax_running_max(&storage.m,win,t,meas);
    else if (request->function==1) result=minmax_running_min(&storage.m,win,t,meas);
    else return 1;
    closure_answer.result=(int)result;
    closure_answer.states[step][0]=result;
    for (unsigned int i=0;i<3;++i) {
      closure_answer.states[step][1+2*i]=storage.m.s[i].t;
      closure_answer.states[step][2+2*i]=storage.m.s[i].v;
    }
  }
  closure_answer.untouched=storage.before!=0x123456789abcdef0UL ||
      storage.after!=0xfedcba9876543210UL;
  return closure_answer.untouched ? 1 : 0;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
int main(void)
{
  for (unsigned int function=0;function<2;++function)
    for (unsigned int seed=0;seed<512;++seed) {
      struct request request={function,seed};
      if (write_closure_driver(&request)) return 1;
      printf("CASE %u %u %d %u",function,seed,closure_answer.result,closure_answer.untouched);
      for (unsigned int step=0;step<8;++step)
        for (unsigned int i=0;i<7;++i) printf(" %u",closure_answer.states[step][i]);
      puts("");
    }
  return 0;
}
#endif
