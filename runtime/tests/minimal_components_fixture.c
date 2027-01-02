// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/module.h>
#include <linux/kprobes.h>
#include <linux/proc_fs.h>
#include <linux/uaccess.h>
#define INTERNAL __attribute__((__noinline__,optnone)) notrace
#define ENTRY __attribute__((__noinline__,optnone,patchable_function_entry(5,0))) __visible notrace
#define MINIMAL_SOURCE_TABLE
#include "minimal_functions.h"
#ifdef NATIVE_ENTRY_NAMES
ENTRY long rt_min_native_copy_a(long x){return rt_min_a(x);}
static const void *const entries[] = {rt_min_a,rt_min_b,rt_min_c,rt_min_native_copy_a};
NOKPROBE_SYMBOL(rt_min_native_copy_a);
#else
static const void *const entries[] = {rt_min_a,rt_min_b,rt_min_c};
#endif
const void *const *const ebpfos_native_entry_functions = entries;
const u32 ebpfos_native_entry_function_count = ARRAY_SIZE(entries);
#ifdef CONFIG_X86_KERNEL_IBT
static const u8 offsets[] = {4,4,4,
#ifdef NATIVE_ENTRY_NAMES
4
#endif
};
#else
static const u8 offsets[] = {0,0,0,
#ifdef NATIVE_ENTRY_NAMES
0
#endif
};
#endif
const u8 *const ebpfos_native_entry_offsets = offsets;
#ifdef NATIVE_ENTRY_NAMES
extern long rt_min_native_a(long);extern long rt_min_native_b(long);
NOKPROBE_SYMBOL(rt_min_native_a);NOKPROBE_SYMBOL(rt_min_native_b);
#else
NOKPROBE_SYMBOL(rt_min_a);NOKPROBE_SYMBOL(rt_min_b);
#endif
NOKPROBE_SYMBOL(rt_min_c);
static long argument = 7;
module_param(argument,long,0600);
static ssize_t values(struct file *f,char __user *buffer,size_t count,loff_t *position) {
 char result[96];long x=READ_ONCE(argument);
#ifdef NATIVE_ENTRY_NAMES
 int size=scnprintf(result,sizeof(result),"%ld,%ld,%ld,%ld\n",rt_min_a(x),rt_min_b(x),rt_min_c(x),rt_min_native_copy_a(x));
#else
 int size=scnprintf(result,sizeof(result),"%ld,%ld,%ld\n",rt_min_a(x),rt_min_b(x),rt_min_c(x));
#endif
 return simple_read_from_buffer(buffer,count,position,result,size);
}
static const struct proc_ops probe={.proc_read=values};
static int __init start(void){return proc_create("rt_minimal_probe",0400,NULL,&probe)?0:-ENOMEM;}
static void __exit finish(void){remove_proc_entry("rt_minimal_probe",NULL);}
module_init(start);module_exit(finish);MODULE_LICENSE("GPL");
