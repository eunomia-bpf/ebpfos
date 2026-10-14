// SPDX-License-Identifier: GPL-2.0-only
// Test-only access to the unchanged native function, in a separate Linux VM.
#include <linux/module.h>
#include <linux/fs.h>
#include <linux/kprobes.h>
#include <linux/sched.h>
static void (*release_exec)(struct task_struct *);
static long oracle_ioctl(struct file *file, unsigned int command, unsigned long argument)
{
  if (command != 1 || argument) return -EINVAL;
  if (!list_empty(&current->pi_state_list)) return -EBUSY;
  release_exec(current);
  return 0;
}
static const struct file_operations operations = {
  .owner = THIS_MODULE, .unlocked_ioctl = oracle_ioctl,
};
static int __init oracle_init(void)
{
  struct kprobe probe = {.symbol_name = "futex_exec_release"};
  int error = register_kprobe(&probe);
  if (error) return error;
  release_exec = (void *)probe.addr;
  unregister_kprobe(&probe);
  return register_chrdev(240, "u_futex_oracle", &operations);
}
static void __exit oracle_exit(void) { unregister_chrdev(240, "u_futex_oracle"); }
module_init(oracle_init); module_exit(oracle_exit);
MODULE_LICENSE("GPL");
