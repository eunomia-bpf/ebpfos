// SPDX-License-Identifier: GPL-2.0-only
#include <linux/module.h>
#include <linux/kprobes.h>
#include <linux/proc_fs.h>
#include <linux/uaccess.h>
#define INTERNAL __attribute__((__noinline__,optnone)) notrace
#define ENTRY __attribute__((__noinline__,optnone,patchable_function_entry(5,0))) __visible notrace
#include "minimal_functions.h"
static const void *const entries[] = {rt_min_a,rt_min_b,rt_min_c};
const void *const *const ebpfos_native_entry_functions = entries;
const u32 ebpfos_native_entry_function_count = ARRAY_SIZE(entries);
#ifdef CONFIG_X86_KERNEL_IBT
static const u8 offsets[] = {4,4,4};
#else
static const u8 offsets[] = {0,0,0};
#endif
const u8 *const ebpfos_native_entry_offsets = offsets;
NOKPROBE_SYMBOL(rt_min_a);NOKPROBE_SYMBOL(rt_min_b);NOKPROBE_SYMBOL(rt_min_c);
static long argument = 7;
module_param(argument,long,0600);
static ssize_t values(struct file *f,char __user *buffer,size_t count,loff_t *position) {
 char result[96];long x=READ_ONCE(argument);
 int size=scnprintf(result,sizeof(result),"%ld,%ld,%ld\n",rt_min_a(x),rt_min_b(x),rt_min_c(x));
 return simple_read_from_buffer(buffer,count,position,result,size);
}
static const struct proc_ops probe={.proc_read=values};
static int __init start(void){return proc_create("rt_minimal_probe",0400,NULL,&probe)?0:-ENOMEM;}
static void __exit finish(void){remove_proc_entry("rt_minimal_probe",NULL);}
module_init(start);module_exit(finish);MODULE_LICENSE("GPL");
