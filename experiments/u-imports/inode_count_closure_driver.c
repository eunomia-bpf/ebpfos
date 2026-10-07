/* SPDX-License-Identifier: GPL-2.0-only */
/* Private source-layout inode; original accounting exports are linked IR. */
#include "types.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
_Static_assert(sizeof(struct inode)==SOURCE_SIZE_inode,"source inode layout");
_Static_assert(__builtin_offsetof(struct inode,i_blocks)==SOURCE_OFFSET_inode_i_blocks,"source blocks");
_Static_assert(__builtin_offsetof(struct inode,i_bytes)==SOURCE_OFFSET_inode_i_bytes,"source remainder");
extern void inode_set_bytes(struct inode *,loff_t);
extern void __inode_add_bytes(struct inode *,loff_t);
extern void __inode_sub_bytes(struct inode *,loff_t);
struct request { unsigned int function,seed; };
struct answer { int result; unsigned int untouched; unsigned long values[4]; };
struct answer closure_answer SEC(".bss.answer");
static struct { unsigned long before; struct inode inode; unsigned long after; } storage;
static const unsigned long initial[]={0,1,511,512,513,1023,65535,0x7fffffffffffffffUL};
static const unsigned long deltas[]={0,1,511,512,513,1023,1048576,0x7fffffffffffffffUL};
static __attribute__((always_inline)) inline unsigned int extra_bytes(void)
{
  unsigned int result=0;
  for (unsigned int i=0;i<sizeof(storage.inode);++i) {
    if ((i>=SOURCE_OFFSET_inode_i_blocks && i<SOURCE_OFFSET_inode_i_blocks+8) ||
        (i>=SOURCE_OFFSET_inode_i_bytes && i<SOURCE_OFFSET_inode_i_bytes+2)) continue;
    result|=((unsigned char *)&storage.inode)[i];
  }
  return result;
}
SEC("syscall") int write_closure_driver(const struct request *request)
{
  unsigned int seed=request->seed&511;
  unsigned long guard=0x123456789abcdef0UL^seed;
  unsigned long start=initial[seed&7],delta=deltas[(seed>>3)&7];
  if (request->function>1) return 1;
  storage.before=storage.after=guard;
  inode_set_bytes(&storage.inode,(loff_t)start);
  if (!request->function) __inode_add_bytes(&storage.inode,(loff_t)delta);
  else __inode_sub_bytes(&storage.inode,(loff_t)delta);
  closure_answer.values[0]=storage.inode.i_blocks;
  closure_answer.values[1]=storage.inode.i_bytes;
  if (!request->function) __inode_sub_bytes(&storage.inode,(loff_t)delta);
  else __inode_add_bytes(&storage.inode,(loff_t)delta);
  closure_answer.values[2]=storage.inode.i_blocks;
  closure_answer.values[3]=storage.inode.i_bytes;
  closure_answer.result=storage.inode.i_blocks!=(start>>9) || storage.inode.i_bytes!=(start&511);
  closure_answer.untouched=extra_bytes() || storage.before!=guard || storage.after!=guard;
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
      if (write_closure_driver(&request)) return 1;
      unsigned long start=initial[seed&7],delta=deltas[(seed>>3)&7];
      unsigned long remainder,blocks;
      if (!function) {
        unsigned long sum=(start&511)+(delta&511);
        blocks=(start>>9)+(delta>>9)+(sum>>9);
        remainder=sum&511;
      } else {
        blocks=(start>>9)-(delta>>9)-((start&511)<(delta&511));
        remainder=(start-delta)&511;
      }
      if (closure_answer.values[0]!=blocks || closure_answer.values[1]!=remainder ||
          closure_answer.values[2]!=(start>>9) || closure_answer.values[3]!=(start&511)) return 1;
      printf("CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,
          closure_answer.result,closure_answer.untouched,closure_answer.values[0],
          closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
    }
  return 0;
}
#endif
