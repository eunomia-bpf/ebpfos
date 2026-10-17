/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef EVAL_NATIVE_MMAP_CALL_H
#define EVAL_NATIVE_MMAP_CALL_H
#include <sys/syscall.h>
#include <unistd.h>
/* syscall() is variadic: its sixth mmap argument is read as a full machine
 * word from the stack. A fixed prototype prevents a literal int zero from
 * leaving that word's high half uninitialized. No runtime guard is added. */
static inline long eval_native_mmap(unsigned long address,unsigned long length,
 unsigned long protection,unsigned long flags,int descriptor,unsigned long offset)
{
 return syscall(SYS_mmap,address,length,protection,flags,(long)descriptor,offset);
}
#endif
