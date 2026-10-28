// SPDX-License-Identifier: GPL-2.0-only
#include <linux/module.h>
#include <linux/kprobes.h>
#include <linux/proc_fs.h>
#define SIDE_ENTRY __attribute__((__noinline__,patchable_function_entry(5,0))) __visible notrace
#include "side_fields_functions.h"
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
 int size=scnprintf(text,sizeof(text),"%lu,%lu,%lu\n",rt_side_state.value,result,read);
 return simple_read_from_buffer(buffer,count,position,text,size);
}
static const struct proc_ops operations={.proc_read=values};
static int __init start(void){return proc_create("rt_side_probe",0400,NULL,&operations)?0:-ENOMEM;}
static void __exit finish(void){remove_proc_entry("rt_side_probe",NULL);}
module_init(start);module_exit(finish);MODULE_LICENSE("GPL");
