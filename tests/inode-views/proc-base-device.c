// SPDX-License-Identifier: GPL-2.0-only
/* Diagnostic: real lookup calls from workers on held proc directory inodes. */
#include <linux/module.h>
#include <linux/capability.h>
#include <linux/cpu.h>
#include <linux/file.h>
#include <linux/fs.h>
#include <linux/magic.h>
#include <linux/miscdevice.h>
#include <linux/uaccess.h>
#include <linux/workqueue.h>
#include "proc-base-control.h"
struct observation {
 struct work_struct work;
 struct file *directory;
 struct rt_proc_base_observation result;
};
static void observe(struct work_struct *work)
{
 struct observation *request=container_of(work,struct observation,work);
 struct inode *inode=file_inode(request->directory);
 const struct inode_operations *ops=READ_ONCE(inode->i_op);
 struct dentry *(*method)(struct inode *,struct dentry *,unsigned int)=READ_ONCE(ops->lookup);
 unsigned int i;
 request->result.has_mm=!!current->mm;
 request->result.method=(unsigned long)method;
 request->result.operations=(unsigned long)ops;
 request->result.inode=(unsigned long)inode;
 if(!method||raw_smp_processor_id()!=request->result.cpu){++request->result.errors;return;}
 inode_lock(inode);
 for(i=0;i<64;++i){
  struct dentry *entry=d_alloc_name(request->directory->f_path.dentry,i&1?"rt-absent-proc-entry":"status"),*result;
  if(!entry){++request->result.errors;break;}
  result=method(inode,entry,0);++request->result.calls;
  if(i&1){
   if(IS_ERR(result)&&PTR_ERR(result)==-ENOENT)++request->result.negative;
   else ++request->result.errors;
  }else{
   struct dentry *found=IS_ERR(result)?NULL:result?result:entry;
   if(found&&d_inode(found)&&S_ISREG(d_inode(found)->i_mode))++request->result.positive;
   else ++request->result.errors;
  }
  if(!IS_ERR_OR_NULL(result))dput(result);
  dput(entry);
 }
 inode_unlock(inode);
}
static long control(struct file *unused,unsigned int command,unsigned long argument)
{
 struct observation request={};struct inode *directory;long error=0;
 if(!capable(CAP_SYS_ADMIN))return -EPERM;
 if(command!=RT_PROC_BASE_OBSERVE)return -ENOTTY;
 if(copy_from_user(&request.result,(void __user *)argument,sizeof(request.result)))return -EFAULT;
 if(request.result.cpu<0||request.result.cpu>=4||!cpu_online(request.result.cpu))return -EINVAL;
 request.directory=fget_raw(request.result.directory);if(!request.directory)return -EBADF;
 directory=file_inode(request.directory);
 if(directory->i_sb->s_magic!=PROC_SUPER_MAGIC||!S_ISDIR(directory->i_mode)){error=-EINVAL;goto out;}
 request.result.calls=request.result.positive=request.result.negative=request.result.errors=0;
 INIT_WORK_ONSTACK(&request.work,observe);
 queue_work_on(request.result.cpu,system_wq,&request.work);flush_work(&request.work);
 destroy_work_on_stack(&request.work);
 if(copy_to_user((void __user *)argument,&request.result,sizeof(request.result)))error=-EFAULT;
out:
 fput(request.directory);return error;
}
static const struct file_operations operations={.owner=THIS_MODULE,.unlocked_ioctl=control};
static struct miscdevice device={.minor=MISC_DYNAMIC_MINOR,.name="rt-proc-base-observe",.fops=&operations};
static int __init start(void){return misc_register(&device);}
static void __exit stop(void){misc_deregister(&device);}
module_init(start);module_exit(stop);MODULE_LICENSE("GPL");
