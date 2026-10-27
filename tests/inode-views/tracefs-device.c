// SPDX-License-Identifier: GPL-2.0-only
/* Diagnostic: enter the directory's actual methods from a kernel worker. */
#include <linux/module.h>
#include <linux/capability.h>
#include <linux/file.h>
#include <linux/fs.h>
#include <linux/miscdevice.h>
#include <linux/mount.h>
#include <linux/stat.h>
#include <linux/uaccess.h>
#include <linux/workqueue.h>
#include "tracefs-control.h"
struct observation {
 struct work_struct work;
 struct file *file;
 struct rt_tracefs_observation result;
};
static void observe(struct work_struct *work)
{
 struct observation *request = container_of(work, struct observation, work);
 struct file *file = request->file;
 struct inode *inode = file_inode(file);
 const struct inode_operations *ops = READ_ONCE(inode->i_op);
 unsigned int i;
 request->result.has_mm = !!current->mm;
 request->result.method = (unsigned long)READ_ONCE(ops->setattr);
 request->result.operations = (unsigned long)ops;
 request->result.inode = (unsigned long)inode;
 if (!ops->setattr || !ops->getattr || mnt_want_write(file->f_path.mnt)) {
  ++request->result.errors;return;
 }
 for (i = 0; i < 64; ++i) {
  struct iattr attr = {.ia_valid = ATTR_MODE};
  struct kstat stat = {};
  inode_lock(inode);attr.ia_mode = inode->i_mode;
  request->result.errors += ops->setattr(file_mnt_idmap(file), file->f_path.dentry, &attr) != 0;
  ++request->result.calls;
  request->result.errors += ops->getattr(file_mnt_idmap(file), &file->f_path, &stat, STATX_BASIC_STATS, 0) != 0;
  request->result.errors += stat.mode != inode->i_mode || stat.size != i_size_read(inode) || stat.blocks != inode->i_blocks;
  request->result.mode = stat.mode;request->result.size = stat.size;request->result.blocks = stat.blocks;
  inode_unlock(inode);
 }
 mnt_drop_write(file->f_path.mnt);
}
static long control(struct file *unused, unsigned int command, unsigned long argument)
{
 struct observation request = {};
 if (!capable(CAP_SYS_ADMIN)) return -EPERM;
 if (command != RT_TRACEFS_OBSERVE) return -ENOTTY;
 if (copy_from_user(&request.result, (void __user *)argument, sizeof(request.result))) return -EFAULT;
 request.file = fget(request.result.descriptor);
 if (!request.file) return -EBADF;
 if (!S_ISDIR(file_inode(request.file)->i_mode)) {fput(request.file);return -EINVAL;}
 request.result.calls = request.result.errors = 0;
 INIT_WORK_ONSTACK(&request.work, observe);queue_work(system_unbound_wq, &request.work);flush_work(&request.work);
 destroy_work_on_stack(&request.work);fput(request.file);
 return copy_to_user((void __user *)argument, &request.result, sizeof(request.result)) ? -EFAULT : 0;
}
static const struct file_operations operations = {.owner=THIS_MODULE, .unlocked_ioctl=control};
static struct miscdevice device = {.minor=MISC_DYNAMIC_MINOR, .name="rt-tracefs-observe", .fops=&operations};
static int __init start(void) {return misc_register(&device);}
static void __exit stop(void) {misc_deregister(&device);}
module_init(start);module_exit(stop);MODULE_LICENSE("GPL");
