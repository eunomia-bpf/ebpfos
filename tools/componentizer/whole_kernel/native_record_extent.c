// SPDX-License-Identifier: GPL-2.0-only
// Test inputs use the configured native headers, including generated config.
#include <linux/fs.h>
#include <linux/mm_types.h>
#include <linux/sched.h>
unsigned long record_extent(unsigned long input);
__attribute__((__noinline__,__used__)) unsigned long record_extent(unsigned long input)
{
 switch(input & 7) {
 case 0: return sizeof(struct task_struct);
 case 1: return __alignof__(struct task_struct);
 case 2: return __builtin_offsetof(struct task_struct,thread);
 case 3: return sizeof(struct mm_struct);
 case 4: return __alignof__(struct mm_struct);
 case 5: return sizeof(struct thread_struct);
 case 6: return sizeof(struct file);
 default: return sizeof(struct vm_area_struct);
 }
}
