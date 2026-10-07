/* SPDX-License-Identifier: GPL-2.0-only */
/* Private construction and full original file-open source bodies. */
#include "types.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
_Static_assert(sizeof(struct inode)==SOURCE_SIZE_inode,"source inode size");
_Static_assert(sizeof(struct file)==SOURCE_SIZE_file,"source file size");
_Static_assert(__builtin_offsetof(struct inode,i_size)==SOURCE_OFFSET_inode_i_size,"source size field");
_Static_assert(__builtin_offsetof(struct file,f_mode)==SOURCE_OFFSET_file_f_mode,"source mode field");
_Static_assert(__builtin_offsetof(struct file,f_flags)==SOURCE_OFFSET_file_f_flags,"source flags field");
_Static_assert(__builtin_offsetof(struct file,f_pos)==SOURCE_OFFSET_file_f_pos,"source position field");
extern int nonseekable_open(struct inode *,struct file *);
extern int stream_open(struct inode *,struct file *);
extern int shmem_file_open(struct inode *,struct file *);
struct request { unsigned int function,seed; };
struct answer { int result; unsigned int untouched; unsigned long values[4]; };
struct answer closure_answer SEC(".bss.answer");
static struct {
  unsigned long before;
  struct inode inode;
  struct file file;
  unsigned long after;
} storage;
/* Values from the pinned include/linux/fs.h and asm-generic/fcntl.h. */
enum { SEEK_BITS=(1U<<2)|(1U<<3)|(1U<<4), ATOMIC_POS=1U<<15,
       STREAM=1U<<21, CAN_ODIRECT=1U<<22, LARGEFILE=00100000 };
static const unsigned int modes[]={0,~0U,SEEK_BITS,ATOMIC_POS,STREAM,CAN_ODIRECT,
  SEEK_BITS|ATOMIC_POS,SEEK_BITS|STREAM,SEEK_BITS|CAN_ODIRECT,
  ATOMIC_POS|STREAM,ATOMIC_POS|CAN_ODIRECT,STREAM|CAN_ODIRECT,
  1,2,0x55555555U,0xaaaaaaaaU};
static const unsigned long sizes[]={0,1,2147483647UL,2147483648UL,
  2147483649UL,0xffffffffUL,1UL<<40,0x7fffffffffffffffUL};
static __attribute__((always_inline)) inline unsigned int extra_bytes(void)
{
  unsigned int result=0;
  for (unsigned int i=0;i<sizeof(storage.inode);++i) {
    if (i>=SOURCE_OFFSET_inode_i_size && i<SOURCE_OFFSET_inode_i_size+8) continue;
    result|=((unsigned char *)&storage.inode)[i];
  }
  for (unsigned int i=0;i<sizeof(storage.file);++i) {
    if ((i>=SOURCE_OFFSET_file_f_mode && i<SOURCE_OFFSET_file_f_mode+4) ||
        (i>=SOURCE_OFFSET_file_f_flags && i<SOURCE_OFFSET_file_f_flags+4) ||
        (i>=SOURCE_OFFSET_file_f_pos && i<SOURCE_OFFSET_file_f_pos+8)) continue;
    result|=((unsigned char *)&storage.file)[i];
  }
  return result;
}
SEC("syscall") int write_closure_driver(const struct request *request)
{
  unsigned int seed=request->seed&511;
  unsigned long guard=0xabcdef0123456789UL^seed;
  unsigned int flags=0x44U|((seed&128)?LARGEFILE:0);
  unsigned long size=sizes[(seed>>4)&7],position=0x123456789abcdefUL^seed;
  if (request->function>1) return 1;
  storage.before=storage.after=guard;
  storage.inode.i_size=size;
  storage.file.f_mode=modes[seed&15];
  storage.file.f_flags=flags;
  storage.file.f_pos=position;
  if (!request->function) {
    if (nonseekable_open(&storage.inode,&storage.file)) return 1;
    closure_answer.values[0]=storage.file.f_mode;
    if (stream_open(&storage.inode,&storage.file)) return 1;
    closure_answer.values[1]=storage.file.f_mode;
    closure_answer.result=shmem_file_open(&storage.inode,&storage.file);
  } else {
    closure_answer.result=shmem_file_open(&storage.inode,&storage.file);
    closure_answer.values[0]=storage.file.f_mode;
    if (stream_open(&storage.inode,&storage.file)) return 1;
    closure_answer.values[1]=storage.file.f_mode;
    if (nonseekable_open(&storage.inode,&storage.file)) return 1;
  }
  closure_answer.values[2]=storage.file.f_mode;
  closure_answer.values[3]=storage.file.f_pos;
  closure_answer.untouched=extra_bytes() || storage.before!=guard || storage.after!=guard ||
    storage.inode.i_size!=(long)size || storage.file.f_flags!=flags || storage.file.f_pos!=(long)position;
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
      unsigned int initial=modes[seed&15];
      unsigned int first=function?(initial|CAN_ODIRECT):(initial&~SEEK_BITS);
      unsigned int second=(first&~(SEEK_BITS|ATOMIC_POS))|STREAM;
      unsigned int final=function?(second&~SEEK_BITS):(second|CAN_ODIRECT);
      int result=!(seed&128) && sizes[(seed>>4)&7]>2147483647UL?-75:0;
      if (closure_answer.result!=result || closure_answer.values[0]!=first ||
          closure_answer.values[1]!=second || closure_answer.values[2]!=final ||
          closure_answer.values[3]!=(0x123456789abcdefUL^seed)) return 1;
      printf("CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,
        closure_answer.result,closure_answer.untouched,closure_answer.values[0],
        closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
    }
  return 0;
}
#endif
