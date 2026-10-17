// SPDX-License-Identifier: GPL-2.0
/* Native ioctl carrier, not a product entry or user-copy implementation. */
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/bpf.h>
#include <linux/sched.h>
#include <linux/uaccess.h>
#include "abi.h"
int kern_sys_bpf(int cmd, union bpf_attr *attr, unsigned int size);
static long invoke(struct file *file, unsigned int operation, unsigned long argument)
{
 struct command request;
 union bpf_attr attr = {};
 unsigned long uncopied;
 int err;
 if (operation != PX3_USER_INVOKE)
  return -EINVAL;
 if (copy_from_user(&request, (void __user *)argument, sizeof(request)))
  return -EFAULT;
 if (request.mode > 3)
  return -EINVAL;
 if (request.context_bytes > sizeof(request.entry))
  return -EINVAL;
 if (request.mode & 1) {
  /* Use the kernel's own sleepable entry/exit and context extent check. */
  attr.test.prog_fd = request.program_fd;
  attr.test.ctx_in = (unsigned long)&request.entry;
  attr.test.ctx_size_in = request.context_bytes;
  err = kern_sys_bpf(BPF_PROG_TEST_RUN, &attr, sizeof(attr));
  if (err)
   return err;
  if (attr.test.retval)
   return -EDOM;
 } else {
  request.entry.value = ~0ULL;
  if (request.mode == 0) {
   uncopied = copy_from_user(&request.entry.value,
                (const void __user *)(unsigned long)request.entry.address, 8);
   request.entry.status = uncopied ? -EFAULT : 0;
   request.entry.uncopied = uncopied;
  } else {
   err = copy_from_user_nofault(&request.entry.value,
                 (const void __user *)(unsigned long)request.entry.address, 8);
   request.entry.status = err;
   request.entry.uncopied = ~0U;
   if (err)
    request.entry.value = 0; /* Same full-zero contract as probe-read helper. */
  }
  request.entry.task = ((u64)task_tgid_vnr(current) << 32) | task_pid_vnr(current);
 }
 if (copy_to_user((void __user *)argument, &request, sizeof(request)))
  return -EFAULT;
 return 0;
}
static const struct file_operations operations = {
 .owner = THIS_MODULE, .unlocked_ioctl = invoke,
};
static struct miscdevice device = {
 .minor = MISC_DYNAMIC_MINOR, .name = "px3-user-memory", .fops = &operations,
};
static int __init start(void) { return misc_register(&device); }
static void __exit stop(void) { misc_deregister(&device); }
module_init(start);
module_exit(stop);
MODULE_LICENSE("GPL");
MODULE_IMPORT_NS("BPF_INTERNAL");
