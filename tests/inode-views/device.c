// SPDX-License-Identifier: GPL-2.0-only
/* Diagnostic transport: Linux creates the file and inode; observe its method. */
#include <linux/module.h>
#include <linux/anon_inodes.h>
#include <linux/capability.h>
#include <linux/completion.h>
#include <linux/fdtable.h>
#include <linux/file.h>
#include <linux/fs.h>
#include <linux/miscdevice.h>
#include <linux/mutex.h>
#include <linux/mount.h>
#include <linux/stat.h>
#include <linux/rcupdate.h>
#include <linux/uaccess.h>
#include <linux/workqueue.h>
#include "control.h"

struct observation {
 struct work_struct work;
 struct inode *inode;
 struct rt_inode_observation result;
 bool hold, released;
 struct completion started, done;
};
static struct observation retained;
static DEFINE_MUTEX(retained_lock);
static bool active;
static const struct file_operations anonymous_operations = {.owner = THIS_MODULE};
struct regular_observation {
 struct work_struct work;
 struct file *file;
 struct rt_regular_inode_observation result;
};
static void observe_regular(struct work_struct *work)
{
 struct regular_observation *request = container_of(work, struct regular_observation, work);
 struct file *file = request->file;
 struct inode *inode = file_inode(file);
 const struct inode_operations *operations = READ_ONCE(inode->i_op);
 int (*setattr)(struct mnt_idmap *, struct dentry *, struct iattr *) = READ_ONCE(operations->setattr);
 int (*getattr)(struct mnt_idmap *, const struct path *, struct kstat *, u32, unsigned int) = READ_ONCE(operations->getattr);
 unsigned int i;
 request->result.has_mm = !!current->mm;
 request->result.inode = (unsigned long)inode;
 request->result.setattr_method = (unsigned long)setattr;
 request->result.getattr_method = (unsigned long)getattr;
 if (!setattr || !getattr || mnt_want_write(file->f_path.mnt)) {
  ++request->result.errors;return;
 }
 for (i = 0; i < 64; ++i) {
  struct iattr attr = {.ia_valid = ATTR_MODE};
  struct kstat stat = {};
  inode_lock(inode);attr.ia_mode = inode->i_mode;
  request->result.errors += setattr(file_mnt_idmap(file), file->f_path.dentry, &attr) != 0;
  ++request->result.setattr_calls;
  request->result.errors += getattr(file_mnt_idmap(file), &file->f_path, &stat, STATX_BASIC_STATS, 0) != 0;
  ++request->result.getattr_calls;
  request->result.errors += stat.mode != inode->i_mode || stat.size != i_size_read(inode) ||
   stat.blocks != ((u64)inode->i_mapping->nrpages << (PAGE_SHIFT - 9));
  request->result.mode = stat.mode;request->result.size = stat.size;request->result.blocks = stat.blocks;
  inode_unlock(inode);
 }
 mnt_drop_write(file->f_path.mnt);
}
static long observe_regular_file(unsigned long argument)
{
 struct regular_observation request = {};
 if (copy_from_user(&request.result, (void __user *)argument, sizeof(request.result))) return -EFAULT;
 request.file = fget(request.result.descriptor);
 if (!request.file) return -EBADF;
 if (!S_ISREG(file_inode(request.file)->i_mode)) {fput(request.file);return -EINVAL;}
 request.result.setattr_calls=request.result.getattr_calls=request.result.errors=0;
 INIT_WORK_ONSTACK(&request.work, observe_regular);queue_work(system_unbound_wq, &request.work);flush_work(&request.work);
 destroy_work_on_stack(&request.work);
 fput(request.file);
 return copy_to_user((void __user *)argument, &request.result, sizeof(request.result)) ? -EFAULT : 0;
}
static void observe(struct work_struct *work)
{
 struct observation *request = container_of(work, struct observation, work);
 int (*method)(struct mnt_idmap *, struct dentry *, struct iattr *);
 unsigned int i;
 if (request->hold) rcu_read_lock();
 method = READ_ONCE(request->inode->i_op)->setattr;
 request->result.method = (unsigned long)method;
 request->result.inode = (unsigned long)request->inode;
 request->result.has_mm = !!current->mm;
 if (request->hold) {
  complete(&request->started);
  while (!READ_ONCE(request->released)) cpu_relax();
 }
 for (i = 0; i < 64; ++i) {
  request->result.result = method(NULL, NULL, NULL);
  request->result.errors += request->result.result != -EOPNOTSUPP;
  ++request->result.calls;
 }
 if (request->hold) {rcu_read_unlock();complete(&request->done);}
}
static long control(struct file *file, unsigned int command, unsigned long argument)
{
 struct rt_inode_observation result;
 struct observation request = {};
 struct file *target;
 int error = 0;
 if (!capable(CAP_SYS_ADMIN)) return -EPERM;
 if (command == RT_INODE_REGULAR) return observe_regular_file(argument);
 if (copy_from_user(&result, (void __user *)argument, sizeof(result))) return -EFAULT;
 if (command == RT_INODE_CREATE) {
  int fd = get_unused_fd_flags(O_CLOEXEC);
  if (fd < 0) return fd;
  target = result.shared ? anon_inode_getfile("rt-inode", &anonymous_operations, NULL, O_RDWR) :
   anon_inode_create_getfile("rt-inode", &anonymous_operations, NULL, O_RDWR, NULL);
  if (IS_ERR(target)) {put_unused_fd(fd);return PTR_ERR(target);}
  fd_install(fd, target);result.descriptor = fd;
 } else if (command == RT_INODE_RCU_END) {
  mutex_lock(&retained_lock);
  if (!active) {mutex_unlock(&retained_lock);return -ENOENT;}
  WRITE_ONCE(retained.released, true);
  wait_for_completion(&retained.done);flush_work(&retained.work);
  result = retained.result;active = false;
  mutex_unlock(&retained_lock);
 } else if (command == RT_INODE_OBSERVE || command == RT_INODE_RCU_BEGIN) {
  target = fget(result.descriptor);
  if (!target) return -EBADF;
  if (command == RT_INODE_RCU_BEGIN) {
   mutex_lock(&retained_lock);
   if (active) error = -EBUSY;
   else {
    memset(&retained, 0, sizeof(retained));retained.inode = file_inode(target);retained.hold = true;
    init_completion(&retained.started);init_completion(&retained.done);
    INIT_WORK(&retained.work, observe);active = true;
    queue_work(system_unbound_wq, &retained.work);wait_for_completion(&retained.started);
    result = retained.result;
   }
   mutex_unlock(&retained_lock);
  } else {
   request.inode = file_inode(target);INIT_WORK(&request.work, observe);
   queue_work(system_unbound_wq, &request.work);flush_work(&request.work);result = request.result;
  }
  fput(target);
  if (error) return error;
 } else return -ENOTTY;
 if (copy_to_user((void __user *)argument, &result, sizeof(result))) return -EFAULT;
 return 0;
}
static const struct file_operations operations = {.owner = THIS_MODULE, .unlocked_ioctl = control};
static struct miscdevice device = {.minor = MISC_DYNAMIC_MINOR, .name = "rt-inode-observe", .fops = &operations};
static int __init start(void) {return misc_register(&device);}
static void __exit stop(void)
{
 WRITE_ONCE(retained.released, true);if (active) flush_work(&retained.work);
 misc_deregister(&device);
}
module_init(start);module_exit(stop);MODULE_LICENSE("GPL");
