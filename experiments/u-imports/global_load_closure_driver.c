/* SPDX-License-Identifier: GPL-2.0-only */
/* Isolated original source globals; no native kernel state is imported. */
#include "types.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
extern unsigned long avenrun[3],calc_load_update,jiffies_64;
extern atomic_long_t calc_load_tasks;
extern void do_timer(unsigned long);
extern void calc_global_load(void);
struct request { unsigned int function,seed; };
struct answer { int result; unsigned int untouched; unsigned long values[8]; };
struct answer closure_answer SEC(".bss.answer");

SEC("syscall") int write_closure_driver(const struct request *request)
{
  unsigned int seed=request->seed&511,selection=request->function;
  if (selection>1) return 1;
  unsigned long now=(seed&128)?~0UL-(seed&31):(seed&31);
  unsigned long ticks=(seed&64)?1251:(seed&7);
  long delta=(long)(seed&31)-16;
  long active=(seed&256)?(long)(1UL<<60):(long)(seed&15)-7;
  unsigned long initial[3]={seed*2048UL,(seed&32)?~0UL:0,(seed&16)?1UL<<60:2048};
  jiffies_64=now;
  calc_load_update=now+delta;
  calc_load_tasks.counter=active;
  for (unsigned int i=0;i<3;++i) avenrun[i]=initial[i];
  if (!selection) do_timer(ticks);
  else calc_global_load();
  closure_answer.values[6]=avenrun[0];
  closure_answer.values[7]=calc_load_update;
  if (!selection) calc_global_load();
  else do_timer(ticks);
  for (unsigned int i=0;i<3;++i) closure_answer.values[i]=avenrun[i];
  closure_answer.values[3]=calc_load_update;
  closure_answer.values[4]=jiffies_64;
  closure_answer.values[5]=calc_load_tasks.counter;
  closure_answer.result=0;
  closure_answer.untouched=jiffies_64!=now+ticks || calc_load_tasks.counter!=active;
  return closure_answer.untouched;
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
      for (unsigned int i=0;i<8;++i) printf(" %lu",closure_answer.values[i]);
      puts("");
    }
  return 0;
}
#endif
