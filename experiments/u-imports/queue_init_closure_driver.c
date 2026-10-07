/* SPDX-License-Identifier: GPL-2.0-only */
/* Private queue construction; original source bodies are linked from IR. */
#include "types.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
_Static_assert(sizeof(struct wait_queue_head)==SOURCE_SIZE_wait_queue_head &&
    sizeof(struct wait_queue_head)==24,"source wait queue");
_Static_assert(sizeof(struct swait_queue_head)==SOURCE_SIZE_swait_queue_head &&
    sizeof(struct swait_queue_head)==24,"source simple wait queue");
_Static_assert(__builtin_offsetof(struct wait_queue_head,head)==8 &&
    SOURCE_OFFSET_wait_queue_head_head==8 &&
    __builtin_offsetof(struct swait_queue_head,task_list)==8 &&
    SOURCE_OFFSET_swait_queue_head_task_list==8,"source list offsets");
_Static_assert(sizeof(spinlock_t)==4 && sizeof(raw_spinlock_t)==4,"source lock words");
struct lock_class_key;
extern void __init_waitqueue_head(struct wait_queue_head *,const char *,struct lock_class_key *);
extern void __init_swait_queue_head(struct swait_queue_head *,const char *,struct lock_class_key *);
struct request { unsigned int function,seed; };
struct answer { int result; unsigned int untouched; unsigned long values[4]; };
struct answer closure_answer SEC(".bss.answer");
typedef unsigned int source_u32 __attribute__((__may_alias__));
SEC("syscall") int write_closure_driver(const struct request *request)
{
  unsigned int seed=request->seed&511,order=request->function;
  if (order>1)return 1;
  unsigned long guard=0x123456789abcdef0UL^seed;
  unsigned int padding=0xa5934c7bU^seed;
  struct { unsigned long before; struct wait_queue_head queue; unsigned long after; } wait={0};
  struct { unsigned long before; struct swait_queue_head queue; unsigned long after; } simple={0};
  wait.before=wait.after=simple.before=simple.after=guard;
  wait.queue.lock.rlock.raw_lock.val.counter=(int)(0xffffffffU-seed);
  simple.queue.lock.raw_lock.val.counter=(int)(seed*0x01010101U);
  *(source_u32 *)((char *)&wait.queue+4)=padding;
  *(source_u32 *)((char *)&simple.queue+4)=~padding;
  if (!order) {
    __init_waitqueue_head(&wait.queue,0,0);
    __init_swait_queue_head(&simple.queue,0,0);
  } else {
    __init_swait_queue_head(&simple.queue,0,0);
    __init_waitqueue_head(&wait.queue,0,0);
  }
  /* Check real pointer identity before normalization; never export addresses.
   * Dereference both stored links in the same live caller frame. */
  closure_answer.untouched=wait.queue.head.next!=&wait.queue.head ||
      wait.queue.head.prev!=&wait.queue.head ||
      simple.queue.task_list.next!=&simple.queue.task_list ||
      simple.queue.task_list.prev!=&simple.queue.task_list;
  closure_answer.untouched|=wait.queue.head.next->prev!=&wait.queue.head ||
      wait.queue.head.prev->next!=&wait.queue.head ||
      simple.queue.task_list.next->prev!=&simple.queue.task_list ||
      simple.queue.task_list.prev->next!=&simple.queue.task_list;
  closure_answer.untouched|=wait.before!=guard || wait.after!=guard ||
      simple.before!=guard || simple.after!=guard ||
      *(source_u32 *)((char *)&wait.queue+4)!=padding ||
      *(source_u32 *)((char *)&simple.queue+4)!=~padding;
  closure_answer.values[0]=(unsigned int)wait.queue.lock.rlock.raw_lock.val.counter |
      (unsigned long)*(source_u32 *)((char *)&wait.queue+4)<<32;
  closure_answer.values[1]=(unsigned int)simple.queue.lock.raw_lock.val.counter |
      (unsigned long)*(source_u32 *)((char *)&simple.queue+4)<<32;
  closure_answer.values[2]=closure_answer.untouched?~0UL:0x0008000800080008UL;
  closure_answer.values[3]=guard;
  closure_answer.result=wait.queue.lock.rlock.raw_lock.val.counter ||
      simple.queue.lock.raw_lock.val.counter;
  return closure_answer.result || closure_answer.untouched;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
int main(void)
{
  for (unsigned int function=0;function<2;++function)
    for (unsigned int seed=0;seed<512;++seed) {
      struct request request={function,seed};
      if (write_closure_driver(&request))return 1;
      printf("CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,
          closure_answer.result,closure_answer.untouched,closure_answer.values[0],
          closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
    }
  return 0;
}
#endif
