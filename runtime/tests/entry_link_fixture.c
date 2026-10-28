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
#ifdef V_ENTRY_FTRACE
#define ENTRY_A BODY
#else
#define ENTRY_A BODY __attribute__((patchable_function_entry(5,0))) notrace
#endif
#if defined(V_ENTRY_FTRACE) && !defined(V_ENTRY_MIXED)
#define ENTRY_B BODY
#else
#define ENTRY_B BODY __attribute__((patchable_function_entry(5,0))) notrace
#endif
ENTRY_A long entry_target_a(long value) { return value + 1; }
ENTRY_B long entry_target_b(long value) { return value + 2; }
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
BODY long *entry_pointer(long *value) { asm volatile("" : "+r"(value)); return value; }
static const void *const entries[] = { entry_target_a, entry_target_b };
#ifdef CONFIG_X86_KERNEL_IBT
static const u8 offsets[] = { 4, 4 };
#else
static const u8 offsets[] = { 0, 0 };
#endif
const void *const *const ebpfos_native_entry_functions = entries;
const u8 *const ebpfos_native_entry_offsets = offsets;
const u32 ebpfos_native_entry_function_count = ARRAY_SIZE(entries);
#ifndef V_ENTRY_FTRACE
NOKPROBE_SYMBOL(entry_target_a);
#endif
#if !defined(V_ENTRY_FTRACE) || defined(V_ENTRY_MIXED)
NOKPROBE_SYMBOL(entry_target_b);
#endif
static ssize_t probe_read(struct file *file, char __user *buffer, size_t length, loff_t *offset)
{
 char result[64];
 int count;
 long first, second;
 if (*offset) return 0;
 first = entry_target_a(7);
 second = entry_target_b(9);
 long anchor = 5;
 count = scnprintf(result, sizeof(result), "%ld,%ld,%d\n", first, second, entry_pointer(&anchor) == &anchor);
 return simple_read_from_buffer(buffer, length, offset, result, count);
}
static const struct proc_ops probe_ops = { .proc_read = probe_read };
static int ready_get(char *buffer, const struct kernel_param *unused)
{ return scnprintf(buffer, PAGE_SIZE, "%d\n", atomic_read(&ready)); }
static const struct kernel_param_ops ready_ops = { .get = ready_get };
module_param_cb(ready, &ready_ops, NULL, 0400);
#ifdef V_ENTRY_FTRACE
#include <linux/ftrace.h>
static struct kprobe text_probe = { .symbol_name = "entry_target_a" };
static bool probe_held, trace_held;
static int text_result;
module_param(text_result, int, 0400);
static void notrace text_observer(unsigned long ip, unsigned long parent,
 struct ftrace_ops *ops, struct ftrace_regs *regs) {}
static struct ftrace_ops text_trace = { .func = text_observer, .flags = FTRACE_OPS_FL_RECURSION };
static int text_test_set(const char *value, const struct kernel_param *unused)
{
 int action, result;
 if (kstrtoint(value, 0, &action)) return -EINVAL;
 switch (action) {
 case 1:
  text_probe.addr = NULL;
  result = register_kprobe(&text_probe);if (!result) probe_held = true;break;
 case 2:
  if (probe_held) unregister_kprobe(&text_probe);probe_held = false;result = 0;break;
 case 3: case 5: case 7:
  result = ftrace_set_filter_ip(&text_trace,
   (unsigned long)(action == 3 ? entry_target_a : entry_bad_version), 0, 1);
  if (!result && action == 7) result = ftrace_set_filter_ip(&text_trace, (unsigned long)entry_target_a, 0, 0);
  if (!result && action == 7) result = ftrace_set_notrace(&text_trace, "entry_target_a", strlen("entry_target_a"), 1);
  if (!result && action != 7) result = register_ftrace_function(&text_trace);
  if (!result && action != 7) trace_held = true;else if (result) ftrace_free_filter(&text_trace);
  break;
 case 8:
  result = register_ftrace_function(&text_trace);if (!result) trace_held = true;break;
 case 4:
  result = trace_held ? unregister_ftrace_function(&text_trace) : 0;
  if (!result) {trace_held = false;ftrace_free_filter(&text_trace);}break;
 case 6:
  result = ftrace_set_filter_ip(&text_trace, (unsigned long)entry_target_a, 0, 1);break;
 case 9:
  result = ftrace_set_notrace(&text_trace, NULL, 0, 1);break;
 default:return -EINVAL;
 }
 WRITE_ONCE(text_result, result);return 0;
}
static const struct kernel_param_ops text_test_ops = { .set = text_test_set };
module_param_cb(text_test, &text_test_ops, NULL, 0200);
#endif
static int __init start(void) { return proc_create("entry_link_probe", 0400, NULL, &probe_ops) ? 0 : -ENOMEM; }
static void __exit finish(void) { remove_proc_entry("entry_link_probe", NULL); }
module_init(start);module_exit(finish);
MODULE_LICENSE("GPL");
