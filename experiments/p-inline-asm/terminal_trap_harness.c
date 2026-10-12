/* SPDX-License-Identifier: GPL-2.0-only */
/* TEST ONLY: task entry for one fatal instruction family, never a fallback. */
#include <linux/bpf.h>
#include <linux/filter.h>
#include <linux/fs.h>
#include <linux/init.h>
#include <linux/kdebug.h>
#include <linux/miscdevice.h>
#include <linux/module.h>
#include <linux/sched.h>
#include <linux/uaccess.h>
#include "terminal_trap_context.h"
extern int terminal_trap_driver(const struct terminal_trap_request *request);
static struct terminal_trap_record record;
static int record_die(struct notifier_block *block, unsigned long event, void *data)
{
 struct die_args *args = data;
 if (event == DIE_TRAP && task_pid_nr(current) == record.pid) {
  record.observed++;
  record.trap = args->trapnr;
  record.signal = args->signr;
  record.error = args->err;
  record.ip = args->regs->ip;
  record.flags = args->regs->flags;
 }
 return NOTIFY_DONE;
}
static struct notifier_block die_observer = { .notifier_call = record_die };
static long trap_ioctl(struct file *file, unsigned int operation, unsigned long argument)
{
 struct terminal_trap_call call;
 struct bpf_prog *program;
 int result;
 if (operation == TERMINAL_TRAP_RECORD)
  return copy_to_user((void __user *)argument, &record, sizeof(record)) ? -EFAULT : 0;
 if (operation != TERMINAL_TRAP_CALL)
  return -ENOTTY;
 if (copy_from_user(&call, (void __user *)argument, sizeof(call)))
  return -EFAULT;
 record = (struct terminal_trap_record){ .pid = task_pid_nr(current) };
 if (call.program_fd < 0)
  return terminal_trap_driver(&call.request);
 program = bpf_prog_get_type(call.program_fd, BPF_PROG_TYPE_SYSCALL);
 if (IS_ERR(program))
  return PTR_ERR(program);
 /* This bounds the declared fixed-size context passed to the stock program. */
 if (program->aux->max_ctx_offset > sizeof(call.request)) {
  bpf_prog_put(program);
  return -EINVAL;
 }
 /* No returning run-context or recursion resource can enclose fatal UD2.
  * This diagnostic program has no per-CPU or sleepable helper operations. */
 result = bpf_prog_run(program, &call.request);
 bpf_prog_put(program);
 return result;
}
static const struct file_operations trap_operations = {
 .owner = THIS_MODULE, .unlocked_ioctl = trap_ioctl,
};
static struct miscdevice trap_device = {
 .minor = MISC_DYNAMIC_MINOR, .name = "terminal_trap_family",
 .fops = &trap_operations, .mode = 0600,
};
static int __init terminal_trap_init(void)
{
 int result = register_die_notifier(&die_observer);
 if (result)
  return result;
 result = misc_register(&trap_device);
 if (result)
  unregister_die_notifier(&die_observer);
 return result;
}
late_initcall(terminal_trap_init);
