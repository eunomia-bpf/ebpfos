// SPDX-License-Identifier: GPL-2.0-only
/* Diagnostic: invoke the actual method of a held procfs inode from a worker. */
#include <linux/module.h>
#include <linux/capability.h>
#include <linux/file.h>
#include <linux/fs.h>
#include <linux/miscdevice.h>
#include <linux/mount.h>
#include <linux/uaccess.h>
#include <linux/workqueue.h>
#include "proc-control.h"
struct observation {struct work_struct work;struct file *file;struct rt_proc_observation result;};
static void observe(struct work_struct *work)
{
 struct observation *request = container_of(work, struct observation, work);
 struct file *file = request->file;struct inode *inode = file_inode(file);
 const struct inode_operations *ops = READ_ONCE(inode->i_op);
 int (*method)(struct mnt_idmap *, struct dentry *, struct iattr *) = READ_ONCE(ops->setattr);
 unsigned int i;
 request->result.has_mm = !!current->mm;request->result.method = (unsigned long)method;
 request->result.operations = (unsigned long)ops;request->result.inode = (unsigned long)inode;
 if (!method || mnt_want_write(file->f_path.mnt)) {++request->result.errors;return;}
 for (i = 0; i < 64; ++i) {
  struct iattr denied = {.ia_valid=ATTR_MODE}, empty = {};
  umode_t mode;
  inode_lock(inode);mode = inode->i_mode;denied.ia_mode = mode;
  request->result.errors += method(file_mnt_idmap(file),file->f_path.dentry,&denied) != -EPERM;
  ++request->result.denied_calls;
  request->result.errors += method(file_mnt_idmap(file),file->f_path.dentry,&empty) != 0;
  ++request->result.empty_calls;
  request->result.errors += inode->i_mode != mode;
  inode_unlock(inode);
 }
 mnt_drop_write(file->f_path.mnt);
}
static long control(struct file *unused,unsigned int command,unsigned long argument)
{
 struct observation request = {};
 if (!capable(CAP_SYS_ADMIN)) return -EPERM;
 if (command != RT_PROC_OBSERVE) return -ENOTTY;
 if (copy_from_user(&request.result,(void __user *)argument,sizeof(request.result))) return -EFAULT;
 request.file = fget_raw(request.result.descriptor);if (!request.file) return -EBADF;
 request.result.denied_calls = request.result.empty_calls = request.result.errors = 0;
 INIT_WORK_ONSTACK(&request.work,observe);queue_work(system_unbound_wq,&request.work);flush_work(&request.work);
 destroy_work_on_stack(&request.work);fput(request.file);
 return copy_to_user((void __user *)argument,&request.result,sizeof(request.result)) ? -EFAULT : 0;
}
static const struct file_operations operations = {.owner=THIS_MODULE,.unlocked_ioctl=control};
static struct miscdevice device = {.minor=MISC_DYNAMIC_MINOR,.name="rt-proc-observe",.fops=&operations};
static int __init start(void) {return misc_register(&device);}
static void __exit stop(void) {misc_deregister(&device);}
module_init(start);module_exit(stop);MODULE_LICENSE("GPL");
