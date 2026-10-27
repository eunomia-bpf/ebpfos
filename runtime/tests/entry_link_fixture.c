// SPDX-License-Identifier: GPL-2.0-only
/* Native source fixtures for BPF entry-link ownership and retirement. */
#include <linux/module.h>
#include <linux/kprobes.h>
#include <linux/delay.h>
#include <linux/atomic.h>
#include <linux/proc_fs.h>
#include <linux/uaccess.h>
static int hold;
static atomic_t ready = ATOMIC_INIT(0);
module_param(hold, int, 0600);
#define BODY __attribute__((__noinline__,optnone)) __visible
#define ENTRY BODY __attribute__((patchable_function_entry(5,0))) notrace
ENTRY long entry_target_a(long value) { return value + 1; }
ENTRY long entry_target_b(long value) { return value + 2; }
BODY long entry_version_a1(long value)
{
 if (READ_ONCE(hold)) {
  atomic_set(&ready, 1);
  while (READ_ONCE(hold)) msleep(10);
  atomic_set(&ready, 0);
 }
 return value + 101;
}
BODY long entry_version_b1(long value) { return value + 202; }
BODY long entry_version_a2(long value) { return value + 1001; }
BODY long entry_version_b2(long value) { return value + 2002; }
BODY long entry_bad_version(void) { return 0; }
static const void *const entries[] = { entry_target_a, entry_target_b };
#ifdef CONFIG_X86_KERNEL_IBT
static const u8 offsets[] = { 4, 4 };
#else
static const u8 offsets[] = { 0, 0 };
#endif
const void *const *const ebpfos_native_entry_functions = entries;
const u8 *const ebpfos_native_entry_offsets = offsets;
const u32 ebpfos_native_entry_function_count = ARRAY_SIZE(entries);
NOKPROBE_SYMBOL(entry_target_a);
NOKPROBE_SYMBOL(entry_target_b);
static ssize_t probe_read(struct file *file, char __user *buffer, size_t length, loff_t *offset)
{
 char result[64];
 int count;
 long first, second;
 if (*offset) return 0;
 first = entry_target_a(7);
 second = entry_target_b(9);
 count = scnprintf(result, sizeof(result), "%ld,%ld\n", first, second);
 return simple_read_from_buffer(buffer, length, offset, result, count);
}
static const struct proc_ops probe_ops = { .proc_read = probe_read };
static int ready_get(char *buffer, const struct kernel_param *unused)
{ return scnprintf(buffer, PAGE_SIZE, "%d\n", atomic_read(&ready)); }
static const struct kernel_param_ops ready_ops = { .get = ready_get };
module_param_cb(ready, &ready_ops, NULL, 0400);
static int __init start(void) { return proc_create("entry_link_probe", 0400, NULL, &probe_ops) ? 0 : -ENOMEM; }
static void __exit finish(void) { remove_proc_entry("entry_link_probe", NULL); }
module_init(start);module_exit(finish);
MODULE_LICENSE("GPL");
