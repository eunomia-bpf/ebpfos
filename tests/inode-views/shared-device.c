// SPDX-License-Identifier: GPL-2.0-only
/* Diagnostic only: the immutable inode table and its patched method entry. */
#include <linux/module.h>
#include <linux/capability.h>
#include <linux/file.h>
#include <linux/fs.h>
#include <linux/miscdevice.h>
#include <linux/mutex.h>
#include <linux/uaccess.h>
#include "shared-control.h"
static struct inode_operations initial;
static const struct inode_operations *original;
static DEFINE_MUTEX(lock);
static long inspect(struct file *unused,unsigned int command,unsigned long argument)
{
 struct rt_shared_inode result={};struct file *file;unsigned long entry;int displacement;
 if (!capable(CAP_SYS_ADMIN)) return -EPERM;
 if (command!=RT_SHARED_INODE_SNAPSHOT) return -ENOTTY;
 if (copy_from_user(&result,(void __user *)argument,sizeof(result))) return -EFAULT;
 file=fget_raw(result.descriptor);if (!file) return -EBADF;
 if (!S_ISDIR(file_inode(file)->i_mode)) {fput(file);return -EINVAL;}
 mutex_lock(&lock);
 if (!original) {original=file_inode(file)->i_op;memcpy(&initial,original,sizeof(initial));}
 result.inode=(unsigned long)file_inode(file);result.operations=(unsigned long)file_inode(file)->i_op;
 result.unchanged=file_inode(file)->i_op==original&&!memcmp(original,&initial,sizeof(initial));
 result.method=(unsigned long)READ_ONCE(original->unlink);result.target=0;
 /* The retained ELF places this diagnostic method's reserved slot at offset zero. */
 entry=result.method;
 if (READ_ONCE(*(u8 *)entry)==0xe9) {memcpy(&displacement,(void *)(entry+1),sizeof(displacement));result.target=entry+5+displacement;}
 mutex_unlock(&lock);fput(file);
 if (result.target!=result.expected) return -ESTALE;
 return copy_to_user((void __user *)argument,&result,sizeof(result))?-EFAULT:0;
}
static const struct file_operations operations={.owner=THIS_MODULE,.unlocked_ioctl=inspect};
static struct miscdevice device={.minor=MISC_DYNAMIC_MINOR,.name="rt-shared-inode",.fops=&operations};
static int __init start(void) {return misc_register(&device);}
static void __exit finish(void) {misc_deregister(&device);}
module_init(start);module_exit(finish);MODULE_LICENSE("GPL");
