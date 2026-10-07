/* SPDX-License-Identifier: GPL-2.0-only */
/* Original tick-to-global-accounting exports, on unpublished source storage. */
#include "types.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
_Static_assert(sizeof(struct rq)==SOURCE_SIZE_rq,"source run-queue size");
_Static_assert(sizeof(struct rq)%sizeof(unsigned long)==0,"whole source words");
_Static_assert(_Alignof(struct rq)>=sizeof(unsigned long),"aligned source words");
_Static_assert(SOURCE_OFFSET_rq_nr_running%8==0 && sizeof(((struct rq *)0)->nr_running)==4,
    "running count occupies the low half of one word");
_Static_assert(SOURCE_OFFSET_rq_nr_uninterruptible%8==0 && sizeof(((struct rq *)0)->nr_uninterruptible)==8 &&
    SOURCE_OFFSET_rq_calc_load_active%8==0 && sizeof(((struct rq *)0)->calc_load_active)==8 &&
    SOURCE_OFFSET_rq_calc_load_update%8==0 && sizeof(((struct rq *)0)->calc_load_update)==8,
    "accounting leaves cover aligned words");
_Static_assert(__builtin_offsetof(struct rq,calc_load_active)==SOURCE_OFFSET_rq_calc_load_active,"active offset");
_Static_assert(__builtin_offsetof(struct rq,calc_load_update)==SOURCE_OFFSET_rq_calc_load_update,"update offset");
extern unsigned long avenrun[3],calc_load_update,jiffies_64;
extern atomic_long_t calc_load_tasks;
extern void do_timer(unsigned long);
extern void calc_global_load(void);
extern void calc_global_load_tick(struct rq *);
#ifdef WRITE_LOAD_EXPORT_DRIVER
extern long calc_load_fold_active(struct rq *,long);
extern void get_avenrun(unsigned long *,unsigned long,int);
extern unsigned long calc_load_n(unsigned long,unsigned long,unsigned long,unsigned int);
#endif
struct request { unsigned int function,seed; };
enum { answer_words=
#ifdef WRITE_LOAD_EXPORT_DRIVER
24
#else
16
#endif
};
struct answer { int result; unsigned int untouched; unsigned long values[answer_words]; };
struct answer closure_answer SEC(".bss.answer");
static struct { unsigned long before[8]; struct rq queue; unsigned long after[8]; } storage;
typedef unsigned long source_word __attribute__((__may_alias__));
#ifdef WRITE_LOAD_EXPORT_DRIVER
static struct { unsigned long before[4],values[3],after[4]; } exported;
#endif

SEC("syscall") int write_closure_driver(const struct request *request)
{
  unsigned int seed=request->seed&511,selection=request->function;
  if (selection>1) return 1;
  unsigned long now=(seed&128)?~0UL-(seed&31):(seed&31);
  unsigned long ticks=((seed>>5)&3)*625UL;
  unsigned long guard=0xa5934c7bdef01268UL^seed;
  long lag=(long)(seed&31)-16;
  jiffies_64=now;
  calc_load_update=now+lag;
  calc_load_tasks.counter=(long)(seed&15)-7;
  avenrun[0]=seed*2048UL;
  avenrun[1]=(seed&32)?~0UL:0;
  avenrun[2]=(seed&16)?1UL<<60:2048;
  /* No unrelated pointer cell carries a fabricated kernel address. */
#pragma clang loop unroll(disable)
  for (unsigned int i=0;i<sizeof(storage.queue)/sizeof(source_word);++i)
    ((volatile source_word *)&storage.queue)[i]=0;
  for (unsigned int i=0;i<8;++i) storage.before[i]=storage.after[i]=guard;
  storage.queue.nr_running=seed&15;
  storage.queue.nr_uninterruptible=(unsigned long)((long)((seed>>4)&15)-8);
  long total=(long)(storage.queue.nr_uninterruptible+storage.queue.nr_running);
  storage.queue.calc_load_active=(seed&256)?total:(long)((seed>>7)&3)-1;
  storage.queue.calc_load_update=now+lag;
  unsigned long initial_active=storage.queue.calc_load_active;
  unsigned long initial_tasks=calc_load_tasks.counter;
#ifdef WRITE_LOAD_EXPORT_DRIVER
  long adjust=(long)((seed>>4)&15)-8;
  closure_answer.values[19]=calc_load_fold_active(&storage.queue,adjust);
  closure_answer.values[20]=calc_load_fold_active(&storage.queue,-adjust);
#endif
  calc_global_load_tick(&storage.queue);
  closure_answer.values[6]=storage.queue.calc_load_active;
  closure_answer.values[7]=calc_load_tasks.counter;
  closure_answer.values[8]=storage.queue.calc_load_update;
  if (!selection) do_timer(ticks);
  else calc_global_load();
  calc_global_load_tick(&storage.queue);
  if (!selection) calc_global_load();
  else do_timer(ticks);
  for (unsigned int i=0;i<3;++i) closure_answer.values[i]=avenrun[i];
  closure_answer.values[3]=calc_load_update;
  closure_answer.values[4]=jiffies_64;
  closure_answer.values[5]=calc_load_tasks.counter;
  closure_answer.values[9]=storage.queue.calc_load_active;
  closure_answer.values[10]=storage.queue.calc_load_update;
  closure_answer.values[11]=storage.queue.nr_running;
  closure_answer.values[12]=storage.queue.nr_uninterruptible;
  closure_answer.values[13]=initial_active;
  closure_answer.values[14]=initial_tasks;
  closure_answer.values[15]=guard;
#ifdef WRITE_LOAD_EXPORT_DRIVER
  unsigned int repetitions=(seed&128)?1U<<(seed&31):seed>>4;
  unsigned long offset=(seed&256)?~0UL:(seed&127)*2048UL;
  for (unsigned int i=0;i<4;++i) exported.before[i]=exported.after[i]=guard;
  for (unsigned int i=0;i<3;++i) exported.values[i]=guard;
  get_avenrun(exported.values,offset,seed&63);
  for (unsigned int i=0;i<3;++i) closure_answer.values[16+i]=exported.values[i];
  unsigned long active=(long)calc_load_tasks.counter>0?calc_load_tasks.counter*2048UL:0;
  closure_answer.values[21]=calc_load_n(avenrun[0],1884UL,active,repetitions);
  closure_answer.values[22]=repetitions;
  closure_answer.values[23]=offset;
#endif
  closure_answer.result=0;
  closure_answer.untouched=jiffies_64!=now+ticks || storage.queue.nr_running!=(seed&15) ||
      storage.queue.nr_uninterruptible!=(unsigned long)((long)((seed>>4)&15)-8);
  for (unsigned int i=0;i<8;++i)
    if (storage.before[i]!=guard || storage.after[i]!=guard) closure_answer.untouched=1;
#ifdef WRITE_LOAD_EXPORT_DRIVER
  for (unsigned int i=0;i<4;++i)
    if (exported.before[i]!=guard || exported.after[i]!=guard) closure_answer.untouched=1;
#endif
  /* Check every other byte, including padding and all untouched pointer cells. */
#pragma clang loop unroll(disable)
  for (unsigned int i=0;i<sizeof(storage.queue)/sizeof(source_word);++i) {
    unsigned int offset=i*sizeof(source_word);
    if (offset==SOURCE_OFFSET_rq_nr_uninterruptible ||
        offset==SOURCE_OFFSET_rq_calc_load_active ||
        offset==SOURCE_OFFSET_rq_calc_load_update) continue;
    source_word value=((volatile source_word *)&storage.queue)[i];
    if (offset==SOURCE_OFFSET_rq_nr_running) value>>=32;
    if (value) closure_answer.untouched=1;
  }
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
      for (unsigned int i=0;i<answer_words;++i) printf(" %lu",closure_answer.values[i]);
      puts("");
    }
  return 0;
}
#endif
