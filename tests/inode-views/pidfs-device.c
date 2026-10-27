// SPDX-License-Identifier: GPL-2.0-only
/* Diagnostic carrier only; all Linux version bodies stay unchanged. */
#include <linux/module.h>
#include <linux/capability.h>
#include <linux/file.h>
#include <linux/fs.h>
#include <linux/mnt_idmapping.h>
#include <linux/miscdevice.h>
#include <linux/uaccess.h>
#include <linux/user_namespace.h>
#include <linux/workqueue.h>
#include "pidfs-control.h"
extern struct mnt_idmap *RT_PIDFS_FIRST_GET(struct mnt_idmap *);
extern struct mnt_idmap *RT_PIDFS_SECOND_GET(struct mnt_idmap *);
static struct mnt_idmap *(*getters[])(struct mnt_idmap *)={
 mnt_idmap_get,RT_PIDFS_FIRST_GET,RT_PIDFS_SECOND_GET,
};
struct observation {struct work_struct work;struct file *file;struct rt_pidfs_observation result;};
static void observe(struct work_struct *work)
{
 struct observation *request=container_of(work,struct observation,work);
 struct rt_pidfs_observation *result=&request->result;struct inode *inode=file_inode(request->file);
 const struct inode_operations *ops=READ_ONCE(inode->i_op);
 struct mnt_idmap *maps[]={&nop_mnt_idmap,&invalid_mnt_idmap};unsigned i,j;
 result->has_mm=!!current->mm;result->inode=(unsigned long)inode;result->operations=(unsigned long)ops;
 result->method=(unsigned long)READ_ONCE(ops->getattr);
 for(j=0;j<2;++j)result->before[j]=READ_ONCE(*(__u32 *)((char *)maps[j]+RT_PIDFS_COUNT_OFFSET));
 if(!ops->getattr){++result->errors;return;}
 for(i=0;i<64;++i){
  struct kstat stat={};int error=ops->getattr(file_mnt_idmap(request->file),&request->file->f_path,&stat,STATX_BASIC_STATS,0);
  ++result->calls;result->errors+=error!=0;
  result->errors+=stat.mode!=(inode->i_mode&~S_IFMT)||stat.size!=i_size_read(inode)||stat.blocks!=inode->i_blocks;
  result->mode=stat.mode;result->size=stat.size;result->blocks=stat.blocks;result->nlink=stat.nlink;
  result->uid=from_kuid(&init_user_ns,stat.uid);result->gid=from_kgid(&init_user_ns,stat.gid);
  for(j=0;j<2;++j){result->errors+=getters[result->generation](maps[j])!=maps[j];++result->idmap_calls;}
 }
 for(j=0;j<2;++j){result->after[j]=READ_ONCE(*(__u32 *)((char *)maps[j]+RT_PIDFS_COUNT_OFFSET));result->errors+=result->before[j]!=1||result->after[j]!=1;}
}
static long control(struct file *file,unsigned int command,unsigned long argument)
{
 struct observation request={};
 if(!capable(CAP_SYS_ADMIN))return -EPERM;
 if(command!=RT_PIDFS_OBSERVE)return -ENOTTY;
 if(copy_from_user(&request.result,(void __user *)argument,sizeof(request.result)))return -EFAULT;
 if(request.result.generation>2)return -EINVAL;
 request.file=fget_raw(request.result.descriptor);if(!request.file)return -EBADF;
 INIT_WORK_ONSTACK(&request.work,observe);queue_work(system_unbound_wq,&request.work);flush_work(&request.work);
 destroy_work_on_stack(&request.work);fput(request.file);
 return copy_to_user((void __user *)argument,&request.result,sizeof(request.result))?-EFAULT:0;
}
static const struct file_operations operations={.owner=THIS_MODULE,.unlocked_ioctl=control};
static struct miscdevice device={.minor=MISC_DYNAMIC_MINOR,.name="rt-pidfs-observe",.fops=&operations};
static int __init start(void){return misc_register(&device);}
static void __exit finish(void){misc_deregister(&device);}
module_init(start);module_exit(finish);MODULE_LICENSE("GPL");
