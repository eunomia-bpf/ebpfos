// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/module.h>
#include <linux/time64.h>
#define PC_NATIVE 1
#include <linux/kprobes.h>
#include <linux/proc_fs.h>
#include <linux/spinlock.h>
#include <linux/refcount.h>
#include <linux/list.h>
#define PC_ENTRY __attribute__((__noinline__,__patchable_function_entry__(5,0))) __visible notrace
#include "pointer_core_functions.h"
struct guard {spinlock_t lock;refcount_t refs;struct list_head list;pc_word token;};
static struct guard guards[2];
struct held_object {PC_PAYLOAD payload;struct pc_cookie cookie;pc_word *owner;};
static struct held_object objects[2]={{.payload={.PC_VALUE=5,.PC_OTHER=19}},
 {.payload={.PC_VALUE=11,.PC_OTHER=23}}};
static const void *const entries[]={rt_pointer_core};
const void *const *const ebpfos_native_entry_functions=entries;
const u32 ebpfos_native_entry_function_count=ARRAY_SIZE(entries);
#ifdef CONFIG_X86_KERNEL_IBT
static const u8 offsets[]={4};
#else
static const u8 offsets[]={0};
#endif
const u8 *const ebpfos_native_entry_offsets=offsets;
NOKPROBE_SYMBOL(rt_pointer_core);
static int retained(void)
{
 for(unsigned i=0;i<2;++i){
  struct guard *g=&guards[i];
  if(objects[i].owner!=&g->token||*objects[i].owner!=0xabcd+i||
     objects[i].cookie.magic!=0xfeed+i||objects[i].cookie.inverse!=~(0xfeedUL+i)||
     refcount_read(&g->refs)!=1||!list_empty(&g->list)||!spin_trylock(&g->lock))return 0;
  spin_unlock(&g->lock);
#ifdef PC_POINTER_READ
  if(objects[i].payload.owner!=(i?&g->token:NULL))return 0;
#endif
 }
 return 1;
}
static ssize_t values(struct file *file,char __user *buffer,size_t bytes,loff_t *offset)
{
 char text[96];pc_word a=rt_pointer_core(&objects[0].payload,3),b=rt_pointer_core(&objects[1].payload,7);
 pc_word alias=rt_pointer_core(&objects[0].payload,11);
 if(!retained())return -EUCLEAN;
 int count=scnprintf(text,sizeof(text),"%lu,%lu,%lu\n",a,b,alias);
 return simple_read_from_buffer(buffer,bytes,offset,text,count);
}
static const struct proc_ops operations={.proc_read=values};
static int __init start(void)
{
 for(unsigned i=0;i<2;++i){struct guard *g=&guards[i];spin_lock_init(&g->lock);refcount_set(&g->refs,1);INIT_LIST_HEAD(&g->list);g->token=0xabcd+i;
  objects[i].owner=&g->token;objects[i].cookie.magic=0xfeed+i;objects[i].cookie.inverse=~(0xfeedUL+i);
#ifdef PC_POINTER_READ
  objects[i].payload.owner=i?&g->token:NULL;
#endif
 }
 return proc_create("rt_pointer_core",0400,NULL,&operations)?0:-ENOMEM;
}
static void __exit finish(void){remove_proc_entry("rt_pointer_core",NULL);}
module_init(start);module_exit(finish);MODULE_LICENSE("GPL");MODULE_DESCRIPTION("CO-RE through native pointer argument diagnostic");
