// SPDX-License-Identifier: GPL-2.0-only OR MIT
/* Native source fixtures for BPF entry-link ownership and retirement. */
#include <linux/module.h>
#include <linux/kprobes.h>
#include <linux/delay.h>
#include <linux/atomic.h>
#include <linux/proc_fs.h>
#include <linux/uaccess.h>
#include <linux/file.h>
#include <linux/pid.h>
#include <linux/sched/task.h>
#include <linux/seq_file.h>
#include <linux/net.h>
static int hold;
static atomic_t ready = ATOMIC_INIT(0);
module_param(hold, int, 0600);
/* Optional scalar-source observer. It runs off the source call path and
 * records the original entry bytes plus every byte-valued argument. */
static unsigned long source_address;
module_param(source_address, ulong, 0400);
static ssize_t source_read(struct file *file, char __user *buffer, size_t length, loff_t *offset)
{
 struct { u8 entry[16]; int values[256]; } result;
 int (*source)(unsigned char) = (void *)source_address;
 if (!source) return -ENOENT;
 memcpy(result.entry, (void *)source, sizeof(result.entry));
 for (unsigned int i = 0; i < ARRAY_SIZE(result.values); ++i) result.values[i] = source(i);
 return simple_read_from_buffer(buffer, length, offset, &result, sizeof(result));
}
static const struct proc_ops source_ops = { .proc_read = source_read };
/* Off-path object snapshots. No replacement entry or application is wrapped.
 * Zero observes the reader; a positive PID observes that continuing task.
 * Each file reference is released before advancing to the next descriptor.
 */
static int objects_pid;
module_param(objects_pid, int, 0600);
static int objects_show(struct seq_file *stream, void *unused)
{
 struct task_struct *task;
 struct pid *pid;
 unsigned int fd = 0;
 int number = READ_ONCE(objects_pid);
 if (number) {
  pid = find_get_pid(number);
  task = get_pid_task(pid, PIDTYPE_PID);
  put_pid(pid);
  if (!task) return -ESRCH;
 } else {
  task = current;
  get_task_struct(task);
 }
 seq_puts(stream, "pid\tstart_ns\ttask\tmm\tstate\tfd\tfile\tinode\tino\tmapping\tpages\tops\tprivate\tsocket\tsk\tsb\tdev\trdev\n");
 for (;;) {
  struct file *file;
  struct inode *inode;
  struct address_space *mapping;
  struct socket *socket;
  rcu_read_lock();
  file = fget_task_next(task, &fd);
  rcu_read_unlock();
  if (!file) break;
  inode = file_inode(file);
  mapping = file->f_mapping;
  socket = S_ISSOCK(inode->i_mode) ? file->private_data : NULL;
  seq_printf(stream, "%d\t%llu\t%px\t%px\t%u\t%u\t%px\t%px\t%lu\t%px\t%lu\t%px\t%px\t%px\t%px\t%px\t%u\t%u\n",
   task_pid_nr(task), task->start_boottime, task, READ_ONCE(task->mm),
   READ_ONCE(task->__state), fd, file, inode, inode->i_ino, mapping,
   mapping ? READ_ONCE(mapping->nrpages) : 0, file->f_op, file->private_data,
   socket, socket ? READ_ONCE(socket->sk) : NULL, inode->i_sb,
   inode->i_sb->s_dev, inode->i_rdev);
  fput(file);
  ++fd;
 }
 put_task_struct(task);
 return 0;
}
static int objects_open(struct inode *inode, struct file *file)
{ return single_open(file, objects_show, NULL); }
static const struct proc_ops objects_ops = {
 .proc_open = objects_open, .proc_read = seq_read,
 .proc_lseek = seq_lseek, .proc_release = single_release,
};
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
static int __init start(void)
{
 if (!proc_create("entry_link_probe", 0400, NULL, &probe_ops)) return -ENOMEM;
 if (!proc_create("entry_link_objects", 0400, NULL, &objects_ops)) {
  remove_proc_entry("entry_link_probe", NULL);return -ENOMEM;
 }
 if (source_address && !proc_create("entry_link_source", 0400, NULL, &source_ops)) {
  remove_proc_entry("entry_link_objects", NULL);
  remove_proc_entry("entry_link_probe", NULL);return -ENOMEM;
 }
 return 0;
}
static void __exit finish(void)
{
 remove_proc_entry("entry_link_objects", NULL);
 remove_proc_entry("entry_link_probe", NULL);
 if (source_address) remove_proc_entry("entry_link_source", NULL);
}
module_init(start);module_exit(finish);
MODULE_LICENSE("GPL");
