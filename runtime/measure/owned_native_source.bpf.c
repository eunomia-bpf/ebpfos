// SPDX-License-Identifier: GPL-2.0-only OR MIT
// Use the actual configured source header, including its layout attributes.
#include <linux/sched.h>
#ifndef CASE
#define CASE 0
#endif
static __attribute__((__used__,__noinline__)) int writer(struct task_struct *task,
                                                unsigned long index)
{
#if CASE == 1
 task->real_parent=(void *)7;
#elif CASE == 2
 *(volatile unsigned char *)((char *)task+sizeof(*task))=7;
#else
 task->comm[index & 15]=7;
#endif
 return 0;
}
