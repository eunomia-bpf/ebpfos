// SPDX-License-Identifier: GPL-2.0-only
/* Diagnostic only. Linux version bodies contain no observation code. */
#include <linux/module.h>
#include <linux/capability.h>
#include <linux/file.h>
#include <linux/fs.h>
#include <linux/miscdevice.h>
#include <linux/mnt_idmapping.h>
#include <linux/mutex.h>
#include <linux/proc_fs.h>
#include <linux/sched/stat.h>
#include <linux/uaccess.h>
#include <linux/user_namespace.h>
#include <linux/workqueue.h>
#include "internal.h"
#include "proc-root-control.h"
static const struct inode_operations *original;
static struct inode_operations initial;
static struct proc_dir_entry *directories[3];
static const char *names[]={"rt-root-binding-0","rt-root-binding-1","rt-root-binding-2"};
static DEFINE_MUTEX(lock);
struct observation {struct work_struct work;struct file *file;struct rt_proc_root_observation result;};
static void observe(struct work_struct *work)
{
 struct observation *request=container_of(work,struct observation,work);
 struct rt_proc_root_observation *result=&request->result;struct inode *inode=file_inode(request->file);
 const struct inode_operations *ops=READ_ONCE(inode->i_op);unsigned i;
 result->inode=(unsigned long)inode;result->operations=(unsigned long)ops;
 result->method=(unsigned long)READ_ONCE(ops->getattr);result->root=(unsigned long)&proc_root;
 result->unchanged=ops==original&&!memcmp(ops,&initial,sizeof(initial));result->has_mm=!!current->mm;
 if(!ops->getattr){++result->errors;return;}
 for(i=0;i<64;++i){
  struct kstat stat={};unsigned long before=nr_processes(),base=READ_ONCE(proc_root.nlink);
  int error=ops->getattr(&nop_mnt_idmap,&request->file->f_path,&stat,STATX_BASIC_STATS,0);
  unsigned long after=nr_processes();++result->calls;
  result->errors+=error!=0||before!=after||base!=READ_ONCE(proc_root.nlink)||stat.nlink!=base+before;
  result->errors+=stat.mode!=inode->i_mode||stat.size!=i_size_read(inode)||stat.blocks!=inode->i_blocks;
  result->mode=stat.mode;result->uid=from_kuid(&init_user_ns,stat.uid);result->gid=from_kgid(&init_user_ns,stat.gid);
  result->size=stat.size;result->blocks=stat.blocks;result->base_nlink=base;result->processes=before;result->nlink=stat.nlink;
 }
}
static void drop_directories(void)
{unsigned i;for(i=0;i<3;++i)if(directories[i]){proc_remove(directories[i]);directories[i]=NULL;}}
static long control(struct file *unused,unsigned int command,unsigned long argument)
{
 struct observation request={};unsigned i;long error=0;
 if(!capable(CAP_SYS_ADMIN))return -EPERM;
 mutex_lock(&lock);
 if(command==RT_PROC_ROOT_ADD){
  if(directories[0]){error=-EALREADY;goto out;}
  for(i=0;i<3;++i)if(!(directories[i]=proc_mkdir(names[i],NULL))){drop_directories();error=-ENOMEM;break;}
  goto out;
 }
 if(command==RT_PROC_ROOT_DROP){drop_directories();goto out;}
 if(command!=RT_PROC_ROOT_OBSERVE){error=-ENOTTY;goto out;}
 if(copy_from_user(&request.result,(void __user *)argument,sizeof(request.result))){error=-EFAULT;goto out;}
 request.file=fget_raw(request.result.descriptor);if(!request.file){error=-EBADF;goto out;}
 if(!S_ISDIR(file_inode(request.file)->i_mode)){fput(request.file);error=-EINVAL;goto out;}
 if(!original){original=file_inode(request.file)->i_op;memcpy(&initial,original,sizeof(initial));}
 INIT_WORK_ONSTACK(&request.work,observe);queue_work(system_unbound_wq,&request.work);flush_work(&request.work);
 destroy_work_on_stack(&request.work);fput(request.file);
 if(copy_to_user((void __user *)argument,&request.result,sizeof(request.result)))error=-EFAULT;
out:mutex_unlock(&lock);return error;
}
static const struct file_operations operations={.owner=THIS_MODULE,.unlocked_ioctl=control};
static struct miscdevice device={.minor=MISC_DYNAMIC_MINOR,.name="rt-proc-root",.fops=&operations};
static int __init start(void){return misc_register(&device);}
static void __exit finish(void){drop_directories();misc_deregister(&device);}
module_init(start);module_exit(finish);MODULE_LICENSE("GPL");
