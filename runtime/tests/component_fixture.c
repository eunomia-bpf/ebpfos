// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/module.h>
#include <linux/kprobes.h>
#include <linux/proc_fs.h>
#include <linux/uaccess.h>
#define BODY __attribute__((__noinline__,optnone,patchable_function_entry(5,0))) __visible notrace
#include "component_functions.h"
struct rt_component_ops {long (*first)(long);long (*second)(long);};
static const struct rt_component_ops rt_component_operations __used = {rt_component_a,rt_component_b};
static long argument_a = 7, argument_b = 9;
module_param(argument_a,long,0600);
module_param(argument_b,long,0600);
static const void *const entries[] = {rt_component_a,rt_component_b};
const void *const *const ebpfos_native_entry_functions = entries;
const u32 ebpfos_native_entry_function_count = ARRAY_SIZE(entries);
#ifdef CONFIG_X86_KERNEL_IBT
static const u8 offsets[] = {4,4};
#else
static const u8 offsets[] = {0,0};
#endif
const u8 *const ebpfos_native_entry_offsets = offsets;
NOKPROBE_SYMBOL(rt_component_a);
NOKPROBE_SYMBOL(rt_component_b);
static ssize_t read_values(struct file *file, char __user *buffer, size_t count, loff_t *position)
{
 char result[96];int size;
 if (*position) return 0;
 size = scnprintf(result,sizeof(result),"%ld,%ld\n",
  rt_component_operations.first(READ_ONCE(argument_a)),
  rt_component_operations.second(READ_ONCE(argument_b)));
 return simple_read_from_buffer(buffer,count,position,result,size);
}
static const struct proc_ops probe = {.proc_read = read_values};
static int __init start(void) {return proc_create("rt_component_probe",0400,NULL,&probe) ? 0 : -ENOMEM;}
static void __exit finish(void) {remove_proc_entry("rt_component_probe",NULL);}
module_init(start);module_exit(finish);MODULE_LICENSE("GPL");
