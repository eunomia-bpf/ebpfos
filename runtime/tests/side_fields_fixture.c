// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/module.h>
#include <linux/kprobes.h>
#include <linux/proc_fs.h>
#define SIDE_ENTRY __attribute__((__noinline__,patchable_function_entry(5,0))) __visible notrace
#include "side_fields_functions.h"
#ifdef SIDE_RETAINED
#include <linux/spinlock.h>
#include <linux/refcount.h>
#include <linux/list.h>
struct side_guard {spinlock_t lock;refcount_t refs;struct list_head node;};
static struct side_guard guard;
static unsigned int retained_checks;
module_param(retained_checks,uint,0400);
#ifdef SIDE_POINTER_READ
static int guard_null;
static int guard_set(const char *text,const struct kernel_param *unused)
{unsigned long n;int error=kstrtoul(text,10,&n);if(error||n>1)return -EINVAL;
 guard_null=n;rt_side_state.guard=n?NULL:&guard;return 0;}
static const struct kernel_param_ops guard_ops={.set=guard_set};
module_param_cb(guard_null,&guard_ops,NULL,0200);
#endif
static int retained_valid(void)
{
#ifdef SIDE_POINTER_READ
 struct side_guard *expected_guard=guard_null?NULL:&guard;
#else
 struct side_guard *expected_guard=&guard;
#endif
 if(rt_side_state.guard!=expected_guard||rt_side_state.cookie.magic!=0xfeed1234UL||
    rt_side_state.cookie.inverse!=~0xfeed1234UL||refcount_read(&guard.refs)!=1||
    !list_empty(&guard.node)||!spin_trylock(&guard.lock))return 0;
 spin_unlock(&guard.lock);++retained_checks;return 1;
}
#endif
struct side_operations {
 unsigned long prefix;
 side_word (*add)(side_word);
 unsigned long gap;
 side_word (*read)(side_word);
};
const struct side_operations rt_side_operations __visible={
 .prefix=19,.add=rt_side_add,.gap=23,.read=rt_side_read};
static const void *const entries[]={rt_side_add,rt_side_read};
const void *const *const ebpfos_native_entry_functions=entries;
const u32 ebpfos_native_entry_function_count=ARRAY_SIZE(entries);
#ifdef CONFIG_X86_KERNEL_IBT
static const u8 offsets[]={4,4};
#else
static const u8 offsets[]={0,0};
#endif
const u8 *const ebpfos_native_entry_offsets=offsets;
NOKPROBE_SYMBOL(rt_side_add);NOKPROBE_SYMBOL(rt_side_read);
static ssize_t values(struct file *file,char __user *buffer,size_t count,loff_t *position)
{
 char text[96];side_word result=rt_side_add(3),read=rt_side_read(0);
#ifdef SIDE_RETAINED
 if(!retained_valid())return -EUCLEAN;
#endif
 int size=scnprintf(text,sizeof(text),"%lu,%lu,%lu\n",rt_side_state.value,result,read);
 return simple_read_from_buffer(buffer,count,position,text,size);
}
static const struct proc_ops operations={.proc_read=values};
static int __init start(void)
{
#ifdef SIDE_RETAINED
 spin_lock_init(&guard.lock);refcount_set(&guard.refs,1);INIT_LIST_HEAD(&guard.node);
 rt_side_state.guard=&guard;
 rt_side_state.cookie.magic=0xfeed1234UL;rt_side_state.cookie.inverse=~0xfeed1234UL;
#endif
 return proc_create("rt_side_probe",0400,NULL,&operations)?0:-ENOMEM;
}
static void __exit finish(void){remove_proc_entry("rt_side_probe",NULL);}
module_init(start);module_exit(finish);MODULE_LICENSE("GPL");
