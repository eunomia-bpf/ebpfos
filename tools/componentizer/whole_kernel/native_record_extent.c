// SPDX-License-Identifier: GPL-2.0-only
// Test inputs use the configured native headers, including generated config.
#include <linux/fs.h>
#include <linux/mm_types.h>
#include <linux/sched.h>
struct extent_input { unsigned long selector; };
static __attribute__((__noinline__)) unsigned long extent_selector(const struct extent_input *value)
{ return value->selector & 7; }
unsigned long record_extent(unsigned long input);
__attribute__((__noinline__,__used__)) unsigned long record_extent(unsigned long input)
{
 struct extent_input value = {input};
 switch(extent_selector(&value)) {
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
