// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/module.h>
#include <linux/kprobes.h>
#include <linux/proc_fs.h>
#include <linux/uaccess.h>

struct tier_record { long prefix, value; };
long tier_abi_target(void *field);
__visible __attribute__((__noinline__,optnone,patchable_function_entry(5,0)))
notrace long tier_abi_target(void *field)
{
 struct tier_record *record = container_of(field, struct tier_record, value);
 return record->prefix + record->value;
}
NOKPROBE_SYMBOL(tier_abi_target);
static const void *const entries[] = { tier_abi_target };
#ifdef CONFIG_X86_KERNEL_IBT
static const u8 offsets[] = { 4 };
#else
static const u8 offsets[] = { 0 };
#endif
const void *const *const ebpfos_native_entry_functions = entries;
const u8 *const ebpfos_native_entry_offsets = offsets;
const u32 ebpfos_native_entry_function_count = ARRAY_SIZE(entries);
static ssize_t probe_read(struct file *file, char __user *buffer, size_t length,
 loff_t *offset)
{
 struct tier_record record = { 20, 7 };
 char output[32];
 int count = scnprintf(output, sizeof(output), "%ld\n", tier_abi_target(&record.value));
 return simple_read_from_buffer(buffer, length, offset, output, count);
}
static const struct proc_ops probe_ops = { .proc_read = probe_read };
static int __init fixture_init(void)
{ return proc_create("tier_abi_probe", 0444, NULL, &probe_ops) ? 0 : -ENOMEM; }
static void __exit fixture_exit(void) { remove_proc_entry("tier_abi_probe", NULL); }
module_init(fixture_init);
module_exit(fixture_exit);
MODULE_LICENSE("GPL");
